import math
from dataclasses import replace

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.distillation_sequence_design.data_loader import Data, load
from minlplib.distillation_sequence_design.gamspy_model import solve


def column_cost(data: Data, top: str, bottom: str) -> float:
    """Compute the cost of one column directly from the equations of the source."""
    rows = {i: row for i, row in data.components.iterrows()}
    flow = {i: data.feed * row["share"] for i, row in rows.items()}
    volatility = {i: row["volatility"] for i, row in rows.items()}

    def underwood(part: str, root: float) -> float:
        return sum(volatility[i] * flow[i] / (volatility[i] - root) for i in part)

    # Find the root of the feed by halving the interval between the two keys.
    low, high = volatility[bottom[0]], volatility[top[-1]]
    keys = high / low
    for _ in range(100):
        middle = (low + high) / 2
        if underwood(top + bottom, middle) > 0:
            high = middle
        else:
            low = middle
    vapor = data.reflux * underwood(top, low)

    def heat(part: str) -> float:
        warm = sum(flow[i] * rows[i]["heat"] for i in part)
        return vapor * warm / sum(flow[i] for i in part)

    energy = data.steam_price * heat(bottom) + data.water_price * heat(top)
    energy *= 100 * 1000 * data.hours / 1e6 * data.heat_factor
    trays = 2 * math.log(49**2) / math.log(keys)
    weight = sum(row["share"] * row["weight"] for row in rows.values())
    density = weight * 0.5 / 0.082 / 358.122
    area = weight / math.sqrt(810 * density) / 0.6 / 329 / 0.8 * vapor * 100
    shell = 4.22 * (603.8 * area * (0.6 * trays + 4) + 5307)
    tray_cost = 1.2 * trays * (571.1 + 406.8 * area + 22.83 * area**2)
    return (energy + shell + tray_cost + 30000) / 1e4


def best_cost(data: Data, mixture: str) -> float:
    """Find the cheapest columns for a mixture by trying all of them."""
    if len(mixture) == 1:
        return 0
    return min(
        column_cost(data, mixture[:cut], mixture[cut:])
        + best_cost(data, mixture[:cut])
        + best_cost(data, mixture[cut:])
        for cut in range(1, len(mixture))
    )


def test_distillation_sequence_design():
    data = load()
    costs, model = solve(data)
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(482.4997971, "MINLPLib, sepasequ_convent")
    assert reference.matches(model.objective_value)
    assert model.objective_value == pytest.approx(482.4997971, abs=1e-5)
    assert model.objective_value == pytest.approx(best_cost(data, "ABCDE"))

    assert len(costs) == 20
    for name, parts in costs.iterrows():
        assert parts.sum() == pytest.approx(column_cost(data, *name.split("/")))
    use = model.container["use"].toDict()
    used = {name for name, value in use.items() if value > 0.5}
    assert used == {"A/BCDE", "B/CDE", "CD/E", "C/D"}


def test_other_sequence():
    # The source reports 489 for these columns, which is not the best choice.
    data = load()
    costs, _ = solve(data)
    total = costs.sum(axis=1)[["A/BCDE", "B/CDE", "C/DE", "D/E"]].sum()
    assert total == pytest.approx(489.08, abs=0.01)


def test_heat():
    # With the right amount of heat, the same columns are best and cost less.
    data = replace(load(), heat_factor=1)
    _, model = solve(data)
    assert model.objective_value == pytest.approx(best_cost(data, "ABCDE"))
    assert model.objective_value == pytest.approx(337.6353, abs=1e-3)
    use = model.container["use"].toDict()
    used = {name for name, value in use.items() if value > 0.5}
    assert used == {"A/BCDE", "B/CDE", "CD/E", "C/D"}
