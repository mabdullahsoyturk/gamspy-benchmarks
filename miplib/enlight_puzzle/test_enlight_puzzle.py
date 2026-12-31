import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from miplib.enlight_puzzle.data_loader import load
from miplib.enlight_puzzle.gamspy_model import build_model, get_moves, solve


@pytest.mark.parametrize(
    ("name", "moves", "source"),
    [
        ("enlight8", 27, "MIPLIB 2017, enlight8"),
        ("enlight_hard", 37, "MIPLIB 2017, enlight_hard"),
        ("enlight6", 17, "[2] in the README"),
        ("enlight15", 69, "[2] in the README"),
    ],
)
def test_moves(name: str, moves: int, source: str):
    board = load(name)
    model = build_model(board)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(moves, source, integer=True).matches(model.objective_value)

    # Play the game.
    pressed = get_moves(model)
    assert pressed.sum() == moves
    for row, column in np.argwhere(pressed):
        for down, right in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= row + down < len(board) and 0 <= column + right < len(board):
                board[row + down, column + right] ^= 1
    assert not board.any()


def test_fewest_moves():
    """On this board, 16 different choices of lamps switch all lamps off."""
    lamps = np.arange(16).reshape(4, 4)
    changes = [
        sum(
            1 << int(lamps[row + down, column + right])
            for down, right in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))
            if 0 <= row + down < 4 and 0 <= column + right < 4
        )
        for row, column in np.ndindex(4, 4)
    ]
    # Try all choices. In a number, bit n is 1 if lamp n has changed.
    results = np.zeros(2**16, dtype=int)
    moves = np.zeros(2**16, dtype=int)
    for lamp, change in enumerate(changes):
        pressed = (np.arange(2**16) >> lamp) & 1
        results ^= pressed * change
        moves += pressed
    solutions = moves[results == 2**16 - 1]
    assert (len(solutions), min(solutions), max(solutions)) == (16, 4, 12)

    model = build_model(np.ones((4, 4), dtype=int))
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == pytest.approx(4)


@pytest.mark.parametrize("name", ["enlight4", "enlight9", "enlight11"])
def test_no_solution(name: str):
    model = build_model(load(name))
    solve(model)
    assert model.status == gp.ModelStatus.IntegerInfeasible
