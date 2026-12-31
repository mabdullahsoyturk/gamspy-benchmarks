import gamspy as gp
import pytest

from common.reference import Proven, Published
from minlplib.furnace_scheduling.data_loader import load
from minlplib.furnace_scheduling.gamspy_model import build_model, get_profit, solve

SOURCE = "MINLPLib, instance {0}, https://www.minlplib.org/{0}.html"


@pytest.mark.parametrize(
    ("name", "value", "best"),
    [
        ("csched1", 30639.25785, 30639.17),
        pytest.param(
            "csched2", 166101.9964, 166321.995, marks=pytest.mark.full_license
        ),
        pytest.param(
            "csched2a", 165398.7013, 165920.014, marks=pytest.mark.full_license
        ),
    ],
)
def test_furnace_scheduling(name: str, value: float, best: float):
    # With the constant of the source, the profit is the published one.
    published = _solve(name, unused_runs=0.01)
    assert Published(value, SOURCE.format(name)).matches(published)

    # Without it, no furnace loses time for feeds that it doesn't process.
    profit = _solve(name, unused_runs=0)
    assert Proven(best, "CPLEX").matches(profit)
    assert profit >= published * (1 - 1e-5)


def _solve(name: str, unused_runs: float) -> float:
    data = load(name, unused_runs)
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal

    # The tangents are above the profit curve, so the value of the model is a bound.
    profit = get_profit(data, model)
    assert profit <= model.objective_value * (1 + 1e-9)
    assert model.objective_value <= profit * (1 + 1e-4)
    return profit
