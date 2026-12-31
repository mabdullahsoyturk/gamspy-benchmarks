import math

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.batch_plant_design.data_loader import load
from minlplib.batch_plant_design.gamspy_model import build_model


def test_batch_plant_design():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status in (
        gp.ModelStatus.Integer,
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.OptimalGlobal,
    )
    assert Published(167427.6571, "MINLPLib, batchdes").matches(model.objective_value)

    # Use the plant: the volumes and numbers of units decide how long everything takes.
    m = model.container
    volume = {key: math.exp(v) for key, v in m["log_volume"].toDict().items()}
    units = {
        stage: int(count)
        for (stage, count), chosen in m["choose"].toDict().items()
        if chosen > 0.5
    }
    assert set(units) == set(data.stages.index)
    hours = 0.0
    for product, demand in data.demand.items():
        batch = min(volume[s] / data.size_factor.loc[product, s] for s in units)
        cycle = max(data.hours.loc[product, s] / units[s] for s in units)
        hours += demand / batch * cycle
    assert hours <= data.horizon * (1 + 1e-6)
    assert all(249.999 <= v <= 2500.001 for v in volume.values())
    cost = sum(
        row["cost"] * units[s] * volume[s] ** row["cost_exponent"]
        for s, row in data.stages.iterrows()
    )
    assert cost == pytest.approx(model.objective_value)
