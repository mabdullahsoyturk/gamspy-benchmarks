from collections import defaultdict
from dataclasses import replace

import gamspy as gp
import pytest

from common.reference import Proven, Published
from minlplib.nonlinear_network_design.data_loader import Data, load
from minlplib.nonlinear_network_design.gamspy_model import build_model, solve


def compute_cost(data: Data, flow: dict[str, float], use: dict[str, float]) -> float:
    """Check the flows, and return their cost."""
    small = 1e-4
    rest = defaultdict(float, data.supply)
    cost = 0.0
    for arc, row in data.arcs.iterrows():
        amount = flow[arc]
        assert -small <= amount <= row["capacity"] + small
        if use[arc] < 0.5:
            assert amount <= small
            continue
        rest[row["start"]] -= amount
        rest[row["end"]] += amount
        cost += row["fixed_cost"] + row["unit_cost"] * amount
        cost += row["square_cost"] * amount**2
    assert max(abs(amount) for amount in rest.values()) < 10 * small
    return cost


ORIGINAL = [pytest.mark.download, pytest.mark.full_license]


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("example", Proven(1106.95, "CPLEX")),
        pytest.param(
            "netgen-1000-3-1-b-b-s", Proven(99668.85, "CPLEX"), marks=ORIGINAL
        ),
        pytest.param(
            "netgen-3000-1-1-b-b-ns",
            Published(495029.001, "MINLPLib, nd_netgen-3000-1-1-b-b-ns_7"),
            marks=ORIGINAL,
        ),
    ],
)
def test_nonlinear_network_design(name: str, reference: Proven | Published):
    data = load(name)
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert reference.matches(model.objective_value)
    m = model.container
    cost = compute_cost(data, m["flow"].toDict(), m["use"].toDict())
    assert cost == pytest.approx(model.objective_value, rel=1e-5)
    # No solution costs much less than this one.
    assert model.objective_estimation >= cost * (1 - 2e-4)


@pytest.mark.parametrize(
    ("name", "share", "cost_before"),
    [
        ("example", 0.5, 1106.95),
        pytest.param("netgen-1000-3-1-b-b-s", 0.2, 99668.85, marks=ORIGINAL),
    ],
)
def test_small_capacities(name: str, share: float, cost_before: float):
    """The capacities don't matter much in the other test, so this one lowers them."""
    data = load(name)
    arcs = data.arcs.assign(capacity=data.arcs["capacity"] * share)
    data = replace(data, arcs=arcs)
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    m = model.container
    flow = m["flow"].toDict()
    cost = compute_cost(data, flow, m["use"].toDict())
    assert cost == pytest.approx(model.objective_value, rel=1e-5)
    # Some arcs are full, which costs more.
    assert max(flow[arc] / most for arc, most in arcs["capacity"].items()) > 0.999
    assert cost > cost_before * 1.1
