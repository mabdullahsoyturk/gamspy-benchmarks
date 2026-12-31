from itertools import product

import gamspy as gp
import numpy as np
import pytest

from common.instances import names
from miplib.fillomino.data_loader import HERE, load
from miplib.fillomino.gamspy_model import (
    build_model,
    get_neighbors,
    get_numbers,
    solve,
)


def count_regions(numbers: np.ndarray) -> int | None:
    """Count the regions of equal numbers, or return None if a size is wrong."""
    neighbors = get_neighbors(numbers)
    left, regions = set(neighbors), 0
    while left:
        region = [left.pop()]
        for cell in region:
            for other in neighbors[cell] & left:
                if numbers[other] == numbers[cell]:
                    left.remove(other)
                    region.append(other)
        if len(region) != numbers[region[0]]:
            return None
        regions += 1
    return regions


def check(clues: np.ndarray, regions: int | None = None):
    model = build_model(clues)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    numbers = get_numbers(model, clues)
    assert (numbers[clues > 0] == clues[clues > 0]).all()
    assert count_regions(numbers) == round(model.objective_value)
    if regions is not None:
        assert model.objective_value == pytest.approx(regions)


def test_default_instance():
    check(load())


@pytest.mark.download
@pytest.mark.parametrize("name", names(HERE))
def test_all_instances(name: str):
    check(load(name))


@pytest.mark.parametrize(
    "clues",
    [
        [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
        [[1, 0, 0], [0, 3, 0], [0, 0, 2]],
        [[0, 3, 0], [0, 0, 0], [3, 0, 1]],
        [[2, 0, 0], [2, 0, 1], [0, 2, 0]],
        [[4, 0, 0], [0, 4, 0], [0, 0, 4]],
        # The best solutions have a region of 4 or 6 cells without a given number.
        [[5, 5, 5], [5, 0, 0], [0, 0, 0]],
        [[3, 3, 3], [0, 0, 0], [0, 0, 0]],
    ],
)
def test_all_grids(clues: list[list[int]]):
    """Compare with all ways to fill a grid with 3 rows and 3 columns."""
    given = np.array(clues)
    fewest = None
    # With three given numbers, no region has more than six cells.
    choices = [[clue] if clue else range(1, 7) for clue in given.flat]
    if not given.any():
        # The whole grid is one region.
        fewest = 1
    else:
        for numbers in product(*choices):
            regions = count_regions(np.array(numbers).reshape(3, 3))
            if regions and (fewest is None or regions < fewest):
                fewest = regions
    if fewest:
        check(given, fewest)
    else:
        model = build_model(given)
        solve(model)
        assert model.status in (
            gp.ModelStatus.IntegerInfeasible,
            gp.ModelStatus.InfeasibleNoSolution,
            gp.ModelStatus.InfeasibleGlobal,
        )
