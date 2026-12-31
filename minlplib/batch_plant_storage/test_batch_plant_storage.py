from itertools import pairwise
from math import exp, log

import gamspy as gp
import pytest

from common.reference import Proven, Published
from minlplib.batch_plant_storage.data_loader import Data, load
from minlplib.batch_plant_storage.gamspy_model import GAP, build_models, solve


def check_plant(data: Data, m: gp.Container, cost: float) -> None:
    """Compute the plant again from the sizes, without logarithms."""
    names = ("together", "in_turns", "volume", "tank", "batch")
    size = {
        name: {key: exp(value) for key, value in m[name].toDict().items()}
        for name in names
    }
    built = m["build_tank"].toDict()
    stages = list(data.time.columns)
    products = data.demand.index
    hours = 0.0
    for product in products:
        cycles = []
        for stage in stages:
            batch = size["batch"][product, stage]
            volume = size["volume"][stage] * size["together"][stage]
            assert batch * data.size_factor.loc[product, stage] <= volume * (1 + 1e-6)
            time = data.time.loc[product, stage]
            cycles.append(time / size["in_turns"][stage] / batch)
        hours += data.demand[product] * max(cycles)
        for stage, after in pairwise(stages):
            batches = [size["batch"][product, s] for s in (stage, after)]
            if built[stage] > 0.5:
                assert max(batches) <= data.most_change * min(batches) * (1 + 1e-6)
                needed = data.tank_factor * max(batches)
                assert size["tank"][stage] >= max(needed, data.tank[0]) * (1 - 1e-6)
            else:
                assert max(batches) == pytest.approx(min(batches))
    assert hours <= data.horizon * (1 + 1e-6)

    total = 0.0
    for stage in stages:
        units = size["together"][stage] * size["in_turns"][stage]
        assert units == pytest.approx(round(units), abs=1e-6)
        assert data.volume[0] - 1e-3 <= size["volume"][stage] <= data.volume[1] + 1e-3
        total += data.unit_cost[0] * units * size["volume"][stage] ** data.unit_cost[1]
        if stage != stages[-1] and built[stage] > 0.5:
            total += data.tank_cost[0] * size["tank"][stage] ** data.tank_cost[1]
    # A missing tank still costs a tiny amount in the model.
    assert total == pytest.approx(cost, rel=1e-4)


def test_batch_plant_storage():
    data = load()
    exact, bound = build_models(data)
    cost, lower = solve(data, exact, bound)
    # The bound is below the cost, except for the tolerances of the solvers.
    assert lower * (1 - 1e-6) <= cost <= lower * (1 + GAP)
    assert Proven(672756.53, "CPLEX and CONOPT").matches(cost)
    check_plant(data, exact.container, cost)


def test_shared_batches():
    """If units can't take turns, some of them have to share a batch."""
    data = load()
    exact, bound = build_models(data)
    m = exact.container
    m["in_turns"].up[m["j"]] = 0
    cost, lower = solve(data, exact, bound)
    assert lower * (1 - 1e-6) <= cost <= lower * (1 + GAP)
    assert max(m["together"].toDict().values()) > 0.5
    check_plant(data, m, cost)


def test_published_limits():
    """With two more limits that MINLPLib has, the cost is the one listed there."""
    data = load()
    exact, bound = build_models(data)
    m = exact.container
    i, j = m["i"], m["j"]
    # A batch has to fit in one unit of any stage, and there is a tank behind each one.
    k = gp.Alias(m, "k", j)
    batch, size_factor = m["batch"], m["size_factor"]
    batch.up[i, j] = gp.Smin(k, log(data.volume[1]) - gp.math.log(size_factor[i, k]))
    all_tanks = gp.Equation(m, "all_tanks", domain=j)
    all_tanks[j].where[~j.last] = m["build_tank"][j] == 1
    models = [
        gp.Model(
            m,
            f"{model.name}_limited",
            equations=[*model.equations, all_tanks],
            problem=model.problem,
            sense=gp.Sense.MIN,
            objective=gp.Sum(j, m["unit_cost"][j])
            + gp.Sum(j.where[~j.last], m["tank_cost"][j]),
        )
        for model in (exact, bound)
    ]
    cost, _ = solve(data, *models)
    assert Published(769440.4204, "MINLPLib, batchs101006m").matches(cost)
