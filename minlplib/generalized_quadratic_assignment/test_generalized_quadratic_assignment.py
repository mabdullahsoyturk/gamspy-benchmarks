from dataclasses import replace

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from minlplib.generalized_quadratic_assignment.data_loader import Data, load
from minlplib.generalized_quadratic_assignment.gamspy_model import build_model, solve


def compute_cost(data: Data, places: np.ndarray) -> float:
    """Check that the departments fit, and add up the cost."""
    used = np.bincount(places, weights=data.size, minlength=len(data.space))
    assert (used <= data.space).all()
    fixed = data.cost[np.arange(len(places)), places].sum()
    return fixed + (data.traffic * data.distance[np.ix_(places, places)]).sum()


def find_lowest(data: Data) -> float:
    """Return the lowest cost, without the model, by trying all assignments."""
    departments, places = data.cost.shape
    grid = np.indices((places,) * departments).reshape(departments, -1).T
    used = np.stack([(data.size * (grid == p)).sum(axis=1) for p in range(places)])
    grid = grid[(used <= data.space[:, None]).all(axis=0)]
    fixed = data.cost[np.arange(departments), grid].sum(axis=1)
    distance = data.distance[grid[:, :, None], grid[:, None, :]]
    return (fixed + (data.traffic * distance).sum(axis=(1, 2))).min()


def test_example():
    data = load()
    reference = Proven(6821, "all assignments", integer=True)
    assert find_lowest(data) == reference.value
    assert data.best_known == reference.value
    cost, places = solve(data, target=reference.value)
    assert reference.matches(cost)
    assert compute_cost(data, places) == pytest.approx(cost)


def test_full_model():
    """For a few departments, the full model finds the best of all assignments."""
    data = load()
    model = build_model(data)
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    assert model.status.name == "OptimalGlobal"
    assert model.objective_value == pytest.approx(find_lowest(data))
    # Without the limits, more departments go to their best place.
    free = replace(data, space=np.full(len(data.space), data.size.sum()))
    assert find_lowest(free) < find_lowest(data)


@pytest.mark.download
def test_published():
    data = load("30-06-95")
    reference = Published(5160920, "HeuristicLab, 30-06-95", integer=True)
    assert data.best_known == reference.value
    cost, places = solve(data, target=reference.value)
    assert reference.matches(cost)
    assert compute_cost(data, places) == pytest.approx(cost)
