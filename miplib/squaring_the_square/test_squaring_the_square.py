import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from miplib.squaring_the_square.gamspy_model import build_model, get_squares, solve


@pytest.mark.parametrize(
    ("size", "count"),
    [
        (7, 9),
        (12, 4),
        (13, 11),
        (17, 12),
        pytest.param(23, 13, marks=pytest.mark.full_license),
    ],
)
def test_squaring_the_square(size: int, count: int):
    model = build_model(size)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    reference = Published(count, "[2] in the README", integer=True)
    assert reference.matches(model.objective_value)

    # Draw the small squares into the large one.
    drawn = np.zeros((size, size), dtype=int)
    squares = get_squares(model)
    for side, row, column in squares:
        assert side < size
        place = drawn[row - 1 : row - 1 + side, column - 1 : column - 1 + side]
        assert place.shape == (side, side)
        place += 1
    assert (drawn == 1).all()
    assert len(squares) == count
