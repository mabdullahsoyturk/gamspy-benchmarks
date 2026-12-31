from collections import Counter

import gamspy as gp
import pytest

from common.reference import Published
from or_library.constrained_guillotine_cutting.data_loader import load
from or_library.constrained_guillotine_cutting.gamspy_model import (
    build_model,
    get_pieces,
)

SOURCE = "https://www.ibr.cs.tu-bs.de/alg/packlib/article/cw-atdcp-77.shtml"


def test_parser():
    data = load("cgcut1")
    assert len(data.pieces) == 7
    assert data.pieces.iloc[0].tolist() == [1, 8, 4, 2, 66]


@pytest.mark.parametrize(
    ("name", "best"),
    [
        ("cgcut1", 244),
        pytest.param("cgcut2", 2892, marks=pytest.mark.full_license),
        pytest.param("cgcut3", 1860, marks=pytest.mark.full_license),
    ],
)
def test_constrained_guillotine_cutting(name, best):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(best, SOURCE, integer=True)
    assert reference.matches(model.objective_value)

    pieces = get_pieces(model)
    value = data.pieces.set_index("piece")["value"]
    assert sum(value[piece] * count for piece, count in pieces.items()) == best

    limit = data.pieces.set_index("piece")["limit"]
    assert all(count <= limit[piece] for piece, count in pieces.items())

    # Cut the plates one after another, from the largest to the smallest.
    take = model.container["take"].records.groupby("p", observed=True)["level"].sum()
    cut = model.container["cut"].records.set_index("k")["level"].round()
    available = Counter({data.cuts.stock: 1})
    for plate in sorted(data.cuts.plates, key=area, reverse=True):
        cuts = data.cuts.cuts.loc[data.cuts.cuts["plate"] == plate, "cut"]
        used = round(take.get(plate, 0)) + sum(cut[str(number)] for number in cuts)
        assert used <= available[plate]
        for number in cuts:
            parts = data.cuts.parts[data.cuts.parts["cut"] == number]
            for part, count in zip(parts["plate"], parts["count"], strict=True):
                available[part] += count * cut[str(number)]


def area(plate: str) -> int:
    length, width = plate.split("x")
    return int(length) * int(width)
