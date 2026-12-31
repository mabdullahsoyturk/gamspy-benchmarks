from dataclasses import replace

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.uncertain_batch_plant_design.data_loader import Data, load
from minlplib.uncertain_batch_plant_design.gamspy_model import build_model, solve

VALUES = {"ex8_2_1b": -979.1782737, "ex8_2_4b": -1197.131899}


def check(data: Data, model: gp.Model):
    """Run the plant in each scenario, and add up the money."""
    volume, batch, production = (
        model.container[name].toDict() for name in ("volume", "batch", "production")
    )
    objective = 0
    for stage, liters in volume.items():
        assert data.least_volume - 1e-6 <= liters <= data.most_volume + 1e-6
        objective += data.cost_factor * liters**data.cost_exponent
        for product, kilograms in batch.items():
            assert kilograms * data.size.loc[product, stage] <= liters + 1e-4
    for scenario in data.demand.index:
        batches = {}
        for product, kilograms in batch.items():
            made = production[product, scenario]
            assert made >= data.least_production[product] - 1e-6
            assert made <= data.demand.loc[scenario, product] + 1e-6
            batches[product] = made / kilograms
            objective -= data.weight[scenario] * data.price[product] * made
        if data.mixed:
            hours = [
                sum(batches[product] * times[product] for product in batches)
                for _, times in data.time.items()
            ]
        else:
            hours = [
                sum(
                    batches[product] * max(data.time.loc[product])
                    for product in batches
                )
            ]
        assert max(hours) <= data.horizon + 1e-6
    assert objective == pytest.approx(model.objective_value, rel=1e-7)


@pytest.mark.parametrize(("name", "reference"), VALUES.items())
def test_uncertain_batch_plant_design(name: str, reference: float):
    data = load(name)
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)
    check(data, model)


def test_limits():
    # Without income, the plant makes as little as it can, in the smallest equipment.
    data = load()
    data = replace(data, price=0 * data.price, least_volume=2000)
    model = build_model(data)
    solve(model)
    check(data, model)
    for volume in model.container["volume"].toDict().values():
        assert volume == pytest.approx(2000)

    # Without a least volume, the least production decides.
    data = replace(data, least_volume=1)
    model = build_model(data)
    solve(model)
    check(data, model)
    volumes = model.container["volume"].toDict()
    assert volumes["stage-2"] == pytest.approx(3 * (160 * 20 + 60 / 0.5 * 4) / 8)


def test_data():
    data = load()
    # The handbook gives these demands and weights as the numbers of the quadrature, and
    # MINLPLib lists the products of weight and price.
    assert data.demand.loc["1-5"].to_list() == pytest.approx([163.752806, 136.247194])
    assert data.demand.loc["3-3"].to_list() == pytest.approx([200, 100])
    assert data.weight["3-3"] * data.price["product-1"] == pytest.approx(4.5327075796)
    assert data.weight["2-3"] * data.price["product-2"] == pytest.approx(0.477174928)
    assert data.least_production.to_list() == [160, 60]
    assert data.size.to_numpy().tolist() == [[2, 3, 4], [4, 6, 3]]
    assert data.time.to_numpy().tolist() == [[8, 20, 8], [16, 4, 4]]
