from dataclasses import replace

import pytest

from common.reference import Proven, Published
from minlplib.ac_optimal_power_flow.data_loader import load
from minlplib.ac_optimal_power_flow.test_ac_optimal_power_flow import (
    check,
    find_lower_bound,
)
from minlplib.optimal_transmission_switching.gamspy_model import build_model, solve


def test_example():
    """The search tries few combinations of lines, but the bound is for all of them."""
    data = load("example-congested")
    model = build_model(data)
    cost, off = solve(model)
    reference = Proven(5949.5544, "our own solve and a convex relaxation")
    assert reference.matches(cost)
    assert reference.matches(find_lower_bound(data, may_switch=True))
    assert off == {"line-6"}
    check(model, "example-congested", simple=False, lines_off=tuple(off))


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "instance", "reference"),
    [
        ("case9", "transswitch0009r", 5296.686204),
        ("case14", "transswitch0014r", 8082.58169),
    ],
)
def test_published(name: str, instance: str, reference: float):
    """MINLPLib's instances have no transformers and no shunts."""
    model = build_model(load(name, simple=True))
    cost, off = solve(model)
    assert Published(reference, f"MINLPLib, {instance}").matches(cost)
    assert not off
    check(model, name, simple=True)


@pytest.mark.download
def test_line_that_is_off():
    model = build_model(load("case14"))
    cost, off = solve(model)
    # The cost is lower than with all lines on.
    assert cost == pytest.approx(8081.4184, abs=1e-3)
    assert off == {"line-6"}
    check(model, "case14", simple=False, lines_off=tuple(off))


def test_line_limits():
    """With a line off, the limits don't matter here, so this test lowers them."""
    data = load("example-congested")
    limits = 0.8 * data.limits
    model = build_model(replace(data, limits=limits))
    cost, off = solve(model)
    check(model, "example-congested", simple=False, lines_off=tuple(off))
    m = model.container
    flow_p, flow_q = m["flow_p"].toDict(), m["flow_q"].toDict()
    share = max(abs(complex(p, flow_q[a])) / limits[a[0]] for a, p in flow_p.items())
    assert share == pytest.approx(1, abs=1e-6)
    assert cost > 5949.5544 + 1


def test_no_solution():
    """The search stops if the demand is too large."""
    data = load("example-congested")
    buses = data.buses.assign(demand_p=10 * data.buses["demand_p"])
    cost, _ = solve(build_model(replace(data, buses=buses)))
    assert cost == float("inf")
