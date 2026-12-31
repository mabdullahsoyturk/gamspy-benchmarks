import gamspy as gp
import pytest

from common.reference import Published
from minlplib.heat_exchanger_network.data_loader import load
from minlplib.heat_exchanger_network.gamspy_model import build_model


def test_heat_exchanger_network():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status in (
        gp.ModelStatus.Integer,
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.OptimalGlobal,
    )
    assert Published(154997.3349, "MINLPLib, synheat").matches(model.objective_value)

    # Compute all temperatures from the exchanged heat, and add up the cost.
    m = model.container
    heat, cooling, heating = (
        m[name].toDict() for name in ("heat", "cooling", "heating")
    )
    hot = {name: [row["supply"]] for name, row in data.hot.iterrows()}
    for name, temperatures in hot.items():
        for stage in ("1", "2"):
            given = sum(heat[name, other, stage] for other in data.cold.index)
            drop = given / data.hot.at[name, "capacity"]
            temperatures.append(temperatures[-1] - drop)
    cold = {name: [row["supply"]] for name, row in data.cold.iterrows()}
    for name, temperatures in cold.items():
        for stage in ("2", "1"):
            taken = sum(heat[other, name, stage] for other in data.hot.index)
            rise = taken / data.cold.at[name, "capacity"]
            temperatures.insert(0, temperatures[0] + rise)

    cost = 0.0

    def add_unit(amount: float, first: float, second: float, transfer: float) -> None:
        nonlocal cost
        assert min(first, second) >= 10 - 1e-4
        mean = (first * second * (first + second) / 2) ** (1 / 3)
        cost += 5500 + 150 * amount * (1 + 1 / transfer) / mean

    for (i, j, stage), amount in heat.items():
        assert amount >= -1e-6
        if amount > 1e-3:
            ends = [hot[i][k] - cold[j][k] for k in (int(stage) - 1, int(stage))]
            add_unit(amount, *ends, 1)
    for i, amount in cooling.items():
        rest = data.hot.at[i, "capacity"] * (hot[i][-1] - data.hot.at[i, "target"])
        assert amount == pytest.approx(rest, abs=1e-3)
        assert amount >= -1e-6
        if amount > 1e-3:
            add_unit(amount, data.hot.at[i, "target"] - 300, hot[i][-1] - 320, 1)
            cost += 15 * amount
    for j, amount in heating.items():
        rest = data.cold.at[j, "capacity"] * (data.cold.at[j, "target"] - cold[j][0])
        assert amount == pytest.approx(rest, abs=1e-3)
        assert amount >= -1e-6
        if amount > 1e-3:
            add_unit(amount, 680 - data.cold.at[j, "target"], 680 - cold[j][0], 5)
            cost += 80 * amount
    assert cost == pytest.approx(model.objective_value, rel=1e-5)
