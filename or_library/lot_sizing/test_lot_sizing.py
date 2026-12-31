from dataclasses import replace
from functools import cache
from itertools import product

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Proven, Published
from or_library.lot_sizing.data_loader import COLUMNS, Data, load, parse
from or_library.lot_sizing.gamspy_model import build_model, get_plan

STUDY = "clsp_sc_study, CLSP_600s.csv"
DECOMPOSITION = "de Araujo et al. (2015), Table 5a"


def get_cost(data: Data, plan: dict[tuple[int, int], float]) -> float:
    """Check the plan without the model, and return its cost."""
    table = data.products.set_index("product")
    demand = data.demand.set_index(["product", "period"])["demand"]
    periods = sorted(data.demand["period"].unique())
    stock = dict.fromkeys(table.index, 0.0)
    cost = 0.0
    for period in periods:
        time = 0.0
        for product_, row in table.iterrows():
            amount = plan.get((product_, period))
            if amount is not None:
                assert amount >= 0
                time += row["setup_time"] + row["unit_time"] * amount
                cost += row["setup_cost"]
                stock[product_] += amount
            stock[product_] -= demand[product_, period]
            assert stock[product_] >= -1e-3
            cost += row["holding_cost"] * stock[product_]
        assert time <= data.capacity + 1e-3
    return cost


def find_lowest(data: Data) -> float:
    """Return the lowest cost, without the model, for a problem with whole numbers.

    The demands in machine time are whole numbers. Then there is a best plan in which
    all amounts are whole numbers in machine time too, so the search tries only those.
    """
    products = data.products.to_dict("records")
    table = data.demand.pivot(index="period", columns="product", values="demand")
    demand = (table * data.products.set_index("product")["unit_time"]).to_numpy()
    demand = demand.astype(int)
    capacity, periods = int(data.capacity), len(demand)

    @cache
    def search(period: int, stock: tuple[int, ...]) -> float:
        if period == periods:
            return 0.0
        useful = demand[period:].sum(axis=0) - stock
        lots = [range(-1, max(amount, 0) + 1) for amount in useful]
        lowest = np.inf
        # A lot of -1 stands for no setup.
        for lot in product(*lots):
            time = sum(
                x + p["setup_time"]
                for x, p in zip(lot, products, strict=True)
                if x >= 0
            )
            left = tuple(
                int(s + max(x, 0) - d)
                for s, x, d in zip(stock, lot, demand[period], strict=True)
            )
            if time > capacity or min(left) < 0:
                continue
            cost = sum(
                (x >= 0) * p["setup_cost"] + p["holding_cost"] * s / p["unit_time"]
                for x, s, p in zip(lot, left, products, strict=True)
            )
            lowest = min(lowest, cost + search(period + 1, left))
        return lowest

    return search(0, (0,) * len(products))


def make_random(seed: int) -> Data:
    """Return a problem with 2 products and 5 periods."""
    random = np.random.default_rng(seed)
    products = pd.DataFrame(random.integers(1, 5, (2, 4)), columns=COLUMNS)
    products.insert(0, "product", [1, 2])
    products["unit_time"] = random.choice([0.5, 1, 2], 2)
    products["setup_cost"] = random.integers(5, 40, 2)
    rows = [
        (k, t, random.choice([0, 1, 2, 3, 4]) / products["unit_time"][k - 1])
        for k in (1, 2)
        for t in range(1, 6)
    ]
    demand = pd.DataFrame(rows, columns=["product", "period", "demand"])
    return Data(float(random.integers(8, 12)), products, demand)


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("example")
    assert data.capacity == 14
    assert data.products.iloc[0].tolist() == [1, 1, 0.5, 2, 36]
    demand = data.demand.set_index(["product", "period"])["demand"]
    assert len(demand) == 3 * 8


@pytest.mark.download
def test_parser_with_original():
    data = load("X11117A")
    assert data.capacity == 1332
    assert data.products.iloc[2].tolist() == [3, 1, 1.2, 17, 50]
    demand = data.demand.set_index(["product", "period"])["demand"]
    assert len(demand) == 10 * 20
    assert (demand[1, 4], demand[9, 1], demand[10, 20]) == (113, 92, 87)


def test_parser_with_two_tables():
    names = [f"1 {k} 2 3" for k in range(1, 18)]
    first = ["1 " * 14 + "5", "2 " * 14 + "6"]
    text = "\n".join(["17 2", "1", "100", *names, *first, "7 8", "9 10", "", "legend"])
    demand = parse(text).demand.set_index(["product", "period"])["demand"]
    assert (demand[15, 1], demand[15, 2]) == (5, 6)
    assert (demand[16, 1], demand[17, 1]) == (7, 8)
    assert (demand[16, 2], demand[17, 2]) == (9, 10)
    with pytest.raises(ValueError, match="wrong length"):
        parse(text.replace("7 8", "7"))


def test_example():
    data = load("example")
    model = build_model(data)
    reference = Proven(416, "our own solve")
    assert reference.matches(solve(model))
    assert reference.matches(get_cost(data, get_plan(model)))


# Together, these problems catch a model without any one of its rules.
@pytest.mark.parametrize("seed", range(4))
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    lowest = find_lowest(data)
    assert solve(model) == pytest.approx(lowest)
    assert get_cost(data, get_plan(model)) == pytest.approx(lowest)


def test_no_stock_at_the_start():
    """Units from later periods must not cover the demand of the first one."""
    data = make_random(0)
    first = data.demand["period"] == 1
    # Each product alone needs all the machine time of the first period. The later
    # periods have enough time left to make the missing units.
    demand = data.capacity * first.map({True: 1, False: 0.3})
    products = data.products.assign(unit_time=1, setup_time=0)
    model = build_model(
        replace(data, products=products, demand=data.demand.assign(demand=demand))
    )
    model.solve()
    assert model.status in (
        gp.ModelStatus.InfeasibleGlobal,
        gp.ModelStatus.IntegerInfeasible,
        gp.ModelStatus.InfeasibleNoSolution,
    )


@pytest.mark.parametrize(
    ("name", "cost", "source"),
    [
        pytest.param("X11117A", 26228.8, STUDY, marks=pytest.mark.download),
        pytest.param("X12129B", 25856.4, STUDY, marks=pytest.mark.download),
    ],
)
def test_published(name, cost, source):
    data = load(name)
    model = build_model(data)
    # The study counts a production cost of 1 per unit, which is the same for all plans.
    reference = Published(cost - data.demand["demand"].sum(), source)
    assert reference.matches(solve(model))
    assert reference.matches(get_cost(data, get_plan(model)))


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        pytest.param(
            "G30",
            Published(37809, DECOMPOSITION, integer=True),
            marks=pytest.mark.download,
        ),
        pytest.param(
            "G57",
            Published(136509, DECOMPOSITION, integer=True),
            marks=pytest.mark.download,
        ),
        pytest.param(
            "X31117A",
            Proven(27521.7, "our own solve"),
            marks=pytest.mark.download,
        ),
    ],
)
def test_other_sets(name, reference):
    data = load(name)
    model = build_model(data)
    assert reference.matches(solve(model))
    assert reference.matches(get_cost(data, get_plan(model)))
