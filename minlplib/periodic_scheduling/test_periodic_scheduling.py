import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.periodic_scheduling.data_loader import NAMES, Data, load
from minlplib.periodic_scheduling.gamspy_model import build_model, solve

PROFIT = {
    "multiplants_mtg2": 7099.186211,
    "multiplants_mtg5": 5924.649301,
    "multiplants_mtg6": 5314.431182,
}


def follow_schedule(data: Data, start: dict, duration: dict, sales: dict) -> float:
    """Check the schedule and return its profit in an hour."""
    products, stages = list(data.products.index), list(data.max_rate.columns)
    cycles = []
    cleaning = 0
    for k in stages:
        order = sorted(products, key=lambda i: start[i, str(k)])
        hours = 0
        for before, after in zip(order, order[1:] + order[:1], strict=True):
            pause = data.changeover[k, before, after]
            hours += duration[before, str(k)] + pause
            cleaning += pause * data.changeover_cost[before]
            if after != order[0]:
                ready = start[before, str(k)] + duration[before, str(k)] + pause
                assert start[after, str(k)] >= ready - 1e-5
        cycles.append(hours)
    cycle = cycles[0]
    assert cycles == pytest.approx([cycle] * len(stages))
    assert data.min_cycle - 1e-6 <= cycle <= data.max_cycle + 1e-6

    tanks = stock = 0
    for i in products:
        assert sales[i] >= data.products.loc[i, "demand"] - 1e-6
        batch = sales[i] * cycle
        for k in stages:
            rate = batch / duration[i, str(k)]
            assert rate <= data.max_rate.loc[i, k] * (1 + 1e-6)
        # The amount between two stages is largest or smallest at one of these times.
        for k in stages[:-1]:
            first, second = (i, str(k)), (i, str(k + 1))
            ends = [start[stage] + duration[stage] for stage in (first, second)]
            times = np.array([start[first], start[second], *ends])
            made = np.clip((times - start[first]) / duration[first], 0, 1)
            used = np.clip((times - start[second]) / duration[second], 0, 1)
            tanks += batch * np.ptp(np.append(made - used, 0))
        stock += sales[i] * (cycle - duration[i, str(stages[-1])]) / 2
    income = sum(data.products.loc[i, "price"] * sales[i] for i in products)
    hourly = (cleaning + data.tank_cost * tanks) / cycle
    return income - hourly - data.storage_cost * stock


@pytest.mark.parametrize("name", NAMES)
def test_periodic_scheduling(name: str):
    data = load(name)
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.Integer
    assert Published(PROFIT[name], f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(PROFIT[name], abs=1e-3)
    m = model.container
    values = (m[key].toDict() for key in ("start", "duration", "sales"))
    assert follow_schedule(data, *values) == pytest.approx(
        model.objective_value, abs=1e-3
    )


def test_data():
    large = load("multiplants_mtg6")
    assert large.max_rate.sum().to_list() == [5060, 4910, 5740]
    assert large.changeover.groupby(level=0).sum().to_list() == [78, 86, 58]
    assert large.products.to_numpy().tolist() == [
        [4, 150],
        [1.5, 250],
        [6.5, 500],
        [3, 50],
    ]
    # Without product D, this is the instance with three products.
    small = load("multiplants_mtg5")
    assert small.products.equals(large.products.drop("D").astype(small.products.dtypes))
    assert small.max_rate.equals(large.max_rate.drop("D"))
    without = [key for key in large.changeover.index if "D" not in key]
    assert small.changeover.equals(large.changeover.loc[without])
    # The one with two stages has the same times and rates.
    two = load("multiplants_mtg2")
    assert two.max_rate.equals(large.max_rate[[1, 2]])
    assert two.changeover.equals(large.changeover.loc[[1, 2]])
