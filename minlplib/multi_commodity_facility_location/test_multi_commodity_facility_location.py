from itertools import product

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.multi_commodity_facility_location.data_loader import load
from minlplib.multi_commodity_facility_location.gamspy_model import build_model

# All digits of MINLPLib, because the shipping cost is a small part of the total
COSTS = {"fac1": 160912612.4, "fac2": 331837498.2, "fac3": 31982309.85}


@pytest.mark.parametrize(("name", "reference"), COSTS.items())
def test_multi_commodity_facility_location(name: str, reference: float):
    data = load(name)
    model = build_model(data)
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalGlobal)
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, abs=0.1)

    # Follow the amounts from the factories to the customers, and add up the cost.
    m = model.container
    ship, serve, is_open = (
        m[symbol].toDict() for symbol in ("ship", "serve", "is_open")
    )
    factories, customers = data.supply.index, data.demand.index
    warehouses, products = data.warehouses.index, data.demand.columns
    assert min(ship.values()) >= -1e-6
    for f, p in product(factories, products):
        shipped = sum(ship[f, w, c, p] for w in warehouses for c in customers)
        assert shipped <= data.supply.loc[f, p] + 1e-6
    cost = sum(
        data.shipping_cost.loc[(f, w, c), p] * amount
        for (f, w, c, p), amount in ship.items()
    )
    for c in customers:
        chosen = [w for w in warehouses if serve[w, c] > 0.5]
        assert len(chosen) == 1
        for w, p in product(warehouses, products):
            wanted = data.demand.loc[c, p] if w in chosen else 0
            got = sum(ship[f, w, c, p] for f in factories)
            assert got == pytest.approx(wanted, abs=1e-5)
    for w, row in data.warehouses.iterrows():
        handled = sum(
            ship[f, w, c, p] for f, c, p in product(factories, customers, products)
        )
        if is_open[w] > 0.5:
            assert row["least"] - 1e-6 <= handled <= row["most"] + 1e-6
            cost += row["fixed_cost"] + row["handling_cost"] * handled**data.exponent
        else:
            assert handled == pytest.approx(0, abs=1e-6)
    assert cost == pytest.approx(model.objective_value, rel=1e-7)


def test_data():
    # In the larger instances, the factories make exactly what the customers need.
    data = load("fac2")
    assert data.supply.sum().to_list() == data.demand.sum().to_list() == [180, 180]
    assert data.supply.to_numpy().max() == 60
