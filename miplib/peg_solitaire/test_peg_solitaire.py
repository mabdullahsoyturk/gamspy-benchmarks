from dataclasses import replace

import gamspy as gp
import pytest

from miplib.peg_solitaire.data_loader import load
from miplib.peg_solitaire.gamspy_model import build_model, get_jumps, solve


@pytest.mark.parametrize(
    "name", ["small", pytest.param("english", marks=pytest.mark.full_license)]
)
def test_peg_solitaire(name: str):
    data = load(name)
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)

    # Play the game.
    pegs = {hole for hole, peg in data.pegs.items() if peg}
    for jump in get_jumps(model):
        start, over, end = data.jumps.loc[jump]
        assert start in pegs
        assert over in pegs
        assert end not in pegs
        # The peg jumps over the hole in the middle.
        for one, middle, two in zip(start, over, end, strict=True):
            assert ord(one) + ord(two) == 2 * ord(middle)
        pegs = pegs - {start, over} | {end}
    assert len(pegs) == 1
    if data.last:
        assert pegs == {data.last}


def test_boards():
    for name, holes, empty, jumps in (
        ("european_a3", 37, "a3", 92),
        ("english", 33, "d4", 76),
    ):
        data = load(name)
        assert len(data.pegs) == holes
        assert [hole for hole, peg in data.pegs.items() if not peg] == [empty]
        assert len(data.jumps) == jumps


@pytest.mark.parametrize(
    ("empty", "last", "solvable"),
    [("b2", None, False), ("a2", None, True), ("a2", "a2", True), ("a2", "b3", False)],
)
def test_all_games(empty: str, last: str | None, solvable: bool):
    """Compare with all games on a small board with 3 rows and 4 columns."""
    data = load("small")
    pegs = {hole: int(hole != empty) for hole in data.pegs if hole[0] != "d"}
    jumps = data.jumps[data.jumps["end"].isin(pegs) & data.jumps["start"].isin(pegs)]
    data = replace(data, pegs=pegs, last=last, jumps=jumps)

    boards = {frozenset(hole for hole, peg in pegs.items() if peg)}
    while len(next(iter(boards))) > 1:
        boards = {
            board - {start, over} | {end}
            for board in boards
            for start, over, end in jumps.itertuples(index=False)
            if start in board and over in board and end not in board
        }
        if not boards:
            break
    ends = {hole for board in boards for hole in board}
    assert (last in ends if last else bool(ends)) == solvable

    model = build_model(data)
    solve(model)
    expected = "OptimalGlobal" if solvable else "IntegerInfeasible"
    assert model.status == gp.ModelStatus[expected]
