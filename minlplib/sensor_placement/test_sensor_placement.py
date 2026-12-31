import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Published
from minlplib.sensor_placement.data_loader import load
from minlplib.sensor_placement.gamspy_model import (
    build_model,
    compute_cost,
    get_shares,
    solve,
)


def solve_and_check(data: pd.DataFrame) -> float:
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    shares = get_shares(model, data)
    assert shares.sum() == pytest.approx(1)
    assert shares.between(0, 1).all()
    cost = compute_cost(shares, data)
    # The solver proved that no solution is better.
    assert model.objective_estimation == pytest.approx(cost, rel=2e-6)
    return cost


@pytest.mark.parametrize(
    "name", ["example", pytest.param("p01_50", marks=pytest.mark.download)]
)
def test_all_combinations(name: str):
    """Compare with the best of all possible numbers of each kind of sensor."""
    data = load(name)
    kinds = data.groupby(["fixed", "energy"]).size().reset_index(name="count")

    def combine(kinds: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Return the fixed cost and the strength of all combinations."""
        fixed, strength = np.zeros(1), np.zeros(1)
        for kind in kinds.itertuples():
            number = np.arange(kind.count + 1)
            fixed = np.add.outer(fixed, number * kind.fixed).ravel()
            strength = np.add.outer(strength, number / kind.energy).ravel()
        return fixed, strength

    half = len(kinds) // 2
    fixed, strength = combine(kinds[:half])
    other_fixed, other_strength = combine(kinds[half:])
    best = np.inf
    for one_fixed, one_strength in zip(other_fixed, other_strength, strict=True):
        with np.errstate(divide="ignore"):
            costs = fixed + one_fixed + 1 / (strength + one_strength)
        best = min(best, costs.min())
    assert solve_and_check(data) == pytest.approx(best, rel=1e-6)


def test_best_shares():
    """Other shares of the placed sensors need more energy."""
    data = load("example")
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    shares = get_shares(model, data)
    rng = np.random.default_rng(1)
    for _ in range(100):
        change = rng.normal(0, 0.01, len(shares))
        other = shares + change - change.mean()
        assert compute_cost(other, data) > compute_cost(shares, data)


@pytest.mark.download
@pytest.mark.full_license
@pytest.mark.parametrize(
    ("name", "cost"), [("radar-2000-10-a-6", 2639), ("radar-3000-10-a-8", 1039)]
)
def test_published(name: str, cost: float):
    reference = Published(cost, f"MINLPLib, {name}_lat_7")
    assert reference.matches(solve_and_check(load(name)))


@pytest.mark.download
@pytest.mark.full_license
def test_many_sensors():
    """With the default tolerance of the solver, the cost is 3,010,869.6 here."""
    cost = solve_and_check(load("radar-3000-500-1000-0"))
    # The first 1,379 sensors in the order of fixed cost times energy cost
    assert cost <= 3_010_860.652
