import random
from functools import cache

import pandas as pd
import pytest

from common import guillotine_cutting
from common.guillotine_cutting import Instance


def test_read(tmp_path):
    path = tmp_path / "tiny.txt"
    path.write_text(" 2 \n 15 10 \n 8 4 66 \n 3 7 35 \n")
    instance = guillotine_cutting.read(path)
    assert instance.stock == (15, 10)
    assert instance.pieces.to_dict("list") == {
        "piece": [1, 2],
        "length": [8, 3],
        "width": [4, 7],
        "value": [66, 35],
    }


def test_read_with_limits(tmp_path):
    path = tmp_path / "tiny.txt"
    path.write_text(" 2 \n 15 10 \n 8 4 2 66 \n 3 7 1 35 \n")
    pieces = guillotine_cutting.read(path).pieces
    assert pieces["limit"].tolist() == [2, 1]
    assert pieces["value"].tolist() == [66, 35]


def test_files_that_do_not_match_their_header_are_rejected(tmp_path):
    path = tmp_path / "tiny.txt"
    path.write_text(" 2 \n 15 10 \n 8 4 66 \n 3 7 \n")
    with pytest.raises(ValueError, match="header"):
        guillotine_cutting.read(path)


def test_find_cuts():
    # Two pieces of 2 x 3 fit on a plate of 5 x 3, after one cut at position 2.
    pieces = pd.DataFrame({"piece": [1], "length": [2], "width": [3], "value": [1]})
    cuts = guillotine_cutting.find_cuts(Instance(stock=(5, 3), pieces=pieces))
    assert cuts.stock == "4x3"
    assert cuts.plates == ["4x3", "2x3"]
    assert cuts.cuts.to_numpy().tolist() == [[1, "4x3"]]
    assert cuts.parts.to_numpy().tolist() == [[1, "2x3", 2]]
    assert cuts.fits.to_numpy().tolist() == [["4x3", 1], ["2x3", 1]]


def best_value(instance: Instance) -> int:
    """Try every cut of every plate, without leaving any out."""
    pieces = instance.pieces[["length", "width", "value"]].to_numpy().tolist()

    @cache
    def best(length: int, width: int) -> int:
        values = [v for a, b, v in pieces if a <= length and b <= width]
        cuts = [best(c, width) + best(length - c, width) for c in range(1, length)]
        cuts += [best(length, c) + best(length, width - c) for c in range(1, width)]
        return max([0, *values, *cuts])

    return best(*instance.stock)


def best_value_with_found_cuts(instance: Instance) -> int:
    found = guillotine_cutting.find_cuts(instance)
    value = instance.pieces.set_index("piece")["value"]

    @cache
    def best(plate: str) -> int:
        values = value[found.fits.loc[found.fits["plate"] == plate, "piece"]].tolist()
        for cut in found.cuts.loc[found.cuts["plate"] == plate, "cut"]:
            parts = found.parts[found.parts["cut"] == cut]
            values.append(sum(best(p) * n for _, p, n in parts.itertuples(index=False)))
        return max([0, *values])

    return best(found.stock)


@pytest.mark.parametrize("seed", range(30))
def test_the_found_cuts_are_enough(seed):
    rng = random.Random(seed)
    stock = rng.randint(6, 18), rng.randint(6, 18)
    pieces = [
        (number, rng.randint(1, stock[0]), rng.randint(1, stock[1]), rng.randint(1, 50))
        for number in range(1, rng.randint(2, 6))
    ]
    instance = Instance(
        stock=stock,
        pieces=pd.DataFrame(pieces, columns=["piece", "length", "width", "value"]),
    )
    assert best_value_with_found_cuts(instance) == best_value(instance)
