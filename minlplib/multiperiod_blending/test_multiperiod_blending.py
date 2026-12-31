from collections import defaultdict

import gamspy as gp
import pytest

from common.reference import Bounded
from minlplib.multiperiod_blending.data_loader import Data, load
from minlplib.multiperiod_blending.gamspy_model import build_models, solve


def compute_profit(data: Data, flows: dict[tuple[str, str, str], float]) -> float:
    """Follow the flows through the tanks and return the profit."""
    small = 1e-5
    pipes = data.pipes.set_index(["start", "end"])
    supply = data.supply.set_index(["supply", "period"])["amount"]
    sales = data.sales.set_index(["product", "period"])
    quality = data.quality.set_index(["property", "supply"])["value"]
    limits = data.limits.set_index(["property", "product"])
    tanks = {tank: dict.fromkeys(data.price.index, 0.0) for tank in data.capacity.index}
    profit = 0.0
    for period in data.periods:
        arrived, left = defaultdict(float), defaultdict(float)
        before = {tank: dict(content) for tank, content in tanks.items()}
        for (start, end, time), amount in flows.items():
            if time != period or amount <= small:
                continue
            pipe = pipes.loc[(start, end)]
            assert pipe["least"] - small <= amount <= pipe["most"] + small
            profit -= pipe["fixed_cost"] + pipe["unit_cost"] * amount
            left[start] += amount
            arrived[end] += amount
            if start in before:
                total = sum(before[start].values())
                mix = {s: part / total for s, part in before[start].items()}
                for s, part in mix.items():
                    tanks[start][s] -= amount * part
            else:
                mix = {start: 1.0}
                profit -= data.price[start] * amount
            if end in tanks:
                for s, part in mix.items():
                    tanks[end][s] += amount * part
            else:
                profit += data.revenue[end] * amount
                for name in quality.index.unique("property"):
                    value = sum(quality[name, s] * part for s, part in mix.items())
                    limit = limits.loc[(name, end)]
                    assert limit["least"] - small <= value <= limit["most"] + small
        # A tank is never filled and emptied in the same period.
        assert not (arrived.keys() & left.keys())
        for tank, content in tanks.items():
            assert min(content.values()) >= -small
            assert sum(content.values()) <= data.capacity[tank] + small
        for s in data.price.index:
            assert left[s] == pytest.approx(supply.get((s, period), 0), abs=small)
        for product in data.revenue.index:
            limit = sales.loc[(product, period)]
            assert limit["least"] - small <= arrived[product] <= limit["most"] + small
    return profit


def test_multiperiod_blending():
    data = load()
    full, simple = build_models(data)
    solve(full, simple)
    # The second step keeps the pipes of the first one and has more freedom.
    pipes = full.container["use"].records
    assert (pipes["lower"] == pipes["upper"]).all()
    assert full.objective_value > simple.objective_value
    assert full.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.Integer)
    # The lower bound is the best value on MINLPLib. The upper bound is from the model
    # without the constraint that all supplies leave a tank with the same share.
    reference = Bounded(296.9225, 405.938, "MINLPLib and CPLEX")
    assert reference.matches(full.objective_value)
    assert full.objective_value == pytest.approx(337.155, rel=1e-4)
    profit = compute_profit(data, full.container["flow"].toDict())
    assert profit == pytest.approx(full.objective_value, abs=1e-2)
