from itertools import combinations, combinations_with_replacement, product

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from miplib.radiation_therapy.data_loader import load
from miplib.radiation_therapy.gamspy_model import build_model, get_shapes, solve


def get_shortest_time(doses: np.ndarray) -> int:
    """Return the shortest total time, which is known from the literature.

    In each row, all increases from left to right need new shapes.
    """
    increases = np.diff(doses, axis=1, prepend=0).clip(min=0)
    return increases.sum(axis=1).max()


def check(doses: np.ndarray, reference: Proven | Published | None = None):
    model = build_model(doses)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    if reference:
        assert reference.matches(model.objective_value)

    shapes = get_shapes(model)
    assert (sum(time * shape for time, shape in shapes) == doses).all()
    for _, shape in shapes:
        # In each row, the open fields are next to each other.
        assert (np.diff(shape, axis=1, prepend=0).clip(min=0).sum(axis=1) <= 1).all()
    total = sum(time for time, _ in shapes)
    assert total == get_shortest_time(doses)
    assert model.objective_value == pytest.approx(
        (doses.size + 1) * total + len(shapes)
    )


@pytest.mark.parametrize("name", ["i6-7", "01"])
def test_radiation_therapy(name: str):
    check(load(name))


def count_shapes(doses: np.ndarray) -> int:
    """Try all shapes for the shortest time, and return the smallest number of them."""
    time, columns = get_shortest_time(doses), doses.shape[1]
    # All ways to open the fields of one row, also none of them.
    rows = [np.zeros(columns, dtype=int)]
    for start, end in combinations(range(columns + 1), 2):
        rows.append(np.array([start <= field < end for field in range(columns)]))
    for number in range(1, time + 1):
        for times in combinations_with_replacement(range(1, time + 1), number):
            if sum(times) == time and all(
                any(
                    (
                        sum(t * row for t, row in zip(times, chosen, strict=True))
                        == dose
                    ).all()
                    for chosen in product(rows, repeat=number)
                )
                for dose in doses
            ):
                return number
    raise AssertionError("There is always a solution with the shortest time")


@pytest.mark.parametrize(
    "doses",
    [
        [[3, 3, 0, 3]],
        [[1, 2, 3]],
        [[2, 0], [1, 1]],
        [[3, 0], [0, 3]],
        [[1, 3, 2], [2, 0, 1]],
        [[2, 1, 3], [4, 4, 1]],
    ],
)
def test_all_shapes(doses: list[list[int]]):
    grid = np.array(doses)
    objective = (grid.size + 1) * get_shortest_time(grid) + count_shapes(grid)
    check(grid, Proven(objective, "all shapes", integer=True))
