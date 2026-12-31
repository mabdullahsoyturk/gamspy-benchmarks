from math import pi

import pytest

from common.reference import Published
from minlplib.water_network_design.data_loader import load_city, load_network
from minlplib.water_network_design.gamspy_model import (
    STEPS,
    build_city_model,
    build_network_model,
    search,
)


def check_balance(pipes, flow, demand, supply) -> None:
    """Check that each place gets as much water as it uses or passes on."""
    left = {place: supply.get(place, 0) - used for place, used in demand.items()}
    for pipe, row in pipes.iterrows():
        left[row["from"]] -= flow[pipe]
        left[row["to"]] += flow[pipe]
    assert list(left.values()) == pytest.approx([0] * len(left), abs=1e-6)


def test_city():
    data = load_city()
    model = search(build_city_model, data, STEPS["water"], target=904.91)
    assert Published(904.9022, "MINLPLib, water").matches(model.objective_value)

    m = model.container
    flow, diameter, head, pumped = (
        m[symbol].toDict() for symbol in ("flow", "diameter", "head", "pumped")
    )
    check_balance(data.pipes, flow, data.demand, pumped)
    for pipe, row in data.pipes.iterrows():
        assert 0.15 - 1e-6 <= diameter[pipe] <= 2 + 1e-6
        loss = 1.03e-3 * row["length"] * flow[pipe] ** 2 / diameter[pipe] ** 5.33
        lost = head[row["from"]] - head[row["to"]]
        assert lost == pytest.approx(loss if flow[pipe] > 0 else -loss, abs=1e-5)
    for place, least in data.least_head.items():
        assert head[place] >= least - 1e-6

    yearly = 0.0
    for place, row in data.reservoirs.iterrows():
        assert -1e-6 <= pumped[place] <= row["supply"] + 1e-6
        lift = head[place] - data.least_head[place]
        yearly += pumped[place] * (row["water_cost"] + row["pump_cost"] * lift)
    building = sum(
        0.069 * row["length"] * diameter[pipe] ** 1.29
        for pipe, row in data.pipes.iterrows()
    )
    assert yearly / 0.1 + building == pytest.approx(model.objective_value, rel=1e-6)


@pytest.mark.parametrize(
    ("name", "reference"), [("shamir", 419000), ("hanoi", 6109620.9)]
)
def test_network(name: str, reference: float):
    data = load_network(name)
    model = search(build_network_model, data, STEPS[name], target=reference + 0.1)
    source = f"MINLPLib, waternd_{name}"
    assert Published(reference, source).matches(model.objective_value)

    m = model.container
    flow, head, choose = (m[symbol].toDict() for symbol in ("flow", "head", "choose"))
    first = data.nodes.index[0]
    total = data.nodes["demand"].sum()
    check_balance(data.pipes, flow, data.nodes["demand"], {first: total})
    for place, row in data.nodes.iterrows():
        pressure = head[place] - row["height"]
        assert row["least_pressure"] - 1e-6 <= pressure <= row["most_pressure"] + 1e-6

    # Water loses pressure in a pipe by the formula of Hazen and Williams.
    cost = 0.0
    for pipe, row in data.pipes.iterrows():
        (size,) = [k for k in data.diameters.index if choose[pipe, str(k)] > 0.5]
        diameter = data.diameters.loc[size, "diameter"]
        assert abs(flow[pipe]) <= pi / 4 * diameter**2 * row["most_speed"] + 1e-6
        loss = 10.7 * row["length"] * abs(flow[pipe] / row["roughness"]) ** 1.852
        loss /= diameter**4.87
        lost = head[row["from"]] - head[row["to"]]
        assert lost == pytest.approx(loss if flow[pipe] > 0 else -loss, abs=0.01)
        cost += row["length"] * data.diameters.loc[size, "cost"]
    assert cost == pytest.approx(reference, abs=0.1)
