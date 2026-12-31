from dataclasses import replace

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.stochastic_inventory_design.data_loader import Data, load
from minlplib.stochastic_inventory_design.gamspy_model import build_model, solve

# Weight of the transport and of the inventory, cost, and number of open centers
COSTS = [
    (0.01, 0.01, 2260.26, 2),
    (0.1, 0.01, 8122.93, 3),
    (0.001, 0.01, 1099.25, 1),
    (0.01, 0.1, 5359.18, 1),
    (0.01, 0.001, 1341.04, 3),
]


def get_cost(data: Data, center: str, served: list[str]) -> float:
    """Compute the cost of a center with the best number of orders."""
    numbers = data.centers.loc[center]
    demand = data.days * data.retailers["demand"]
    amount = demand[served].sum()
    transport = numbers["unit_shipping"] + data.distance_cost[center]
    cost = numbers["opening_cost"]
    cost += data.transport_weight * (transport * demand)[served].sum()
    each_order = numbers["order_cost"]
    each_order += data.transport_weight * numbers["fixed_shipping"]
    holding = data.inventory_weight * data.holding_cost
    orders = max((holding * amount / 2 / each_order) ** 0.5, 1)
    cost += each_order * orders + holding * amount / 2 / orders
    variance = data.lead_time * (data.retailers["deviation"] ** 2)[served].sum()
    return cost + holding * data.service * variance**0.5


@pytest.mark.parametrize(("transport", "inventory", "reference", "count"), COSTS)
def test_stochastic_inventory_design(
    transport: float, inventory: float, reference: float, count: int
):
    data = replace(load(), transport_weight=transport, inventory_weight=inventory)
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    source = "You and Grossmann, minlp.org, table 1"
    assert Published(reference, source).matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, abs=0.006)

    serve = model.container["serve"].toDict()
    centers = {}
    for retailer in data.retailers.index:
        (center,) = [j for j in data.centers.index if serve[retailer, j] > 0.5]
        centers.setdefault(center, []).append(retailer)
    assert len(centers) == count
    cost = sum(get_cost(data, center, served) for center, served in centers.items())
    assert cost == pytest.approx(model.objective_value, rel=1e-6)


def test_minlplib():
    model = build_model(load())
    solve(model)
    reference = Published(2260.256563, "MINLPLib, supplychain")
    assert reference.matches(model.objective_value)
    assert model.objective_value == pytest.approx(2260.256563, abs=1e-3)


def test_data():
    # Not all numbers have an effect on the best solutions.
    data = load()
    assert data.distance_cost.sum().to_list() == pytest.approx([6.24, 7.62, 5.96])
    assert data.distance_cost.sum(axis=1).to_list() == pytest.approx(
        [4.92, 2.76, 1.48, 1.50, 3.44, 5.72]
    )
    assert data.retailers.prod(axis=1).to_list() == [
        2850,
        7850,
        1150,
        18720,
        1875,
        15360,
    ]
