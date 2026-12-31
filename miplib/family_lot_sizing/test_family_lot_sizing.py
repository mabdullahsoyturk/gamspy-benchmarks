import functools
import itertools

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Bounded
from miplib.family_lot_sizing.data_loader import Data, load
from miplib.family_lot_sizing.gamspy_model import build_model, improve, relax_and_fix

# Two families with two items and one item. In period 3, the capacity is too small for
# the demand, so some units must be made earlier.
SMALL = Data(
    demand=pd.DataFrame(
        [[2, 0, 4, 1], [1, 3, 2, 0], [0, 4, 5, 2]],
        index=["a", "b", "c"],
        columns=[1, 2, 3, 4],
    ),
    items=pd.DataFrame(
        {
            "family": ["one", "one", "two"],
            "setup_time": [1, 1, 2],
            "setup_cost": [6, 4, 8],
            "holding_cost": [1, 2, 1],
        },
        index=["a", "b", "c"],
    ),
    families=pd.DataFrame(
        {"setup_time": [1, 1], "setup_cost": [12, 10]}, index=["one", "two"]
    ),
    capacity=pd.Series([12, 10, 11, 8], index=[1, 2, 3, 4]),
)


def cost(data: Data, m: gp.Container) -> float:
    """Follow the production, check all rules, and return the cost."""
    share, demand = m["share"].toDict(), data.demand
    made = pd.DataFrame(0.0, index=demand.index, columns=demand.columns)
    for (item, period, use), value in share.items():
        assert value >= -1e-9
        made.loc[item, int(period)] += value * demand.loc[item, int(use)]
    stock = (made - demand).cumsum(axis="columns")
    assert stock.min().min() > -1e-5
    assert stock.iloc[:, -1].max() < 1e-5

    total = stock.mul(data.items["holding_cost"], axis="index").sum().sum()
    items, families = m["item_setup"].toDict(), m["family_setup"].toDict()
    for period in demand.columns:
        time = made[period].sum()
        for item, row in data.items.iterrows():
            setup = round(items[item, str(period)])
            assert setup or made.loc[item, period] < 1e-3
            assert setup <= round(families[row["family"], str(period)])
            time += setup * row["setup_time"]
            total += setup * row["setup_cost"]
        for family, row in data.families.iterrows():
            setup = round(families[family, str(period)])
            time += setup * row["setup_time"]
            total += setup * row["setup_cost"]
        assert time <= data.capacity[period] + 1e-3
    return total


def cheapest(data: Data) -> float:
    """Try all plans with whole units, period by period, without a solver."""
    count = len(data.items)
    demand = {period: data.demand[period].to_list() for period in data.demand}
    capacity = data.capacity.to_dict()
    holding = data.items["holding_cost"].to_list()
    choices = []
    for setups in itertools.product((False, True), repeat=count):
        used = data.items[list(setups)]
        tables = (used, data.families.loc[used["family"].unique()])
        time = sum(int(table["setup_time"].sum()) for table in tables)
        fixed = sum(int(table["setup_cost"].sum()) for table in tables)
        choices.append((setups, time, fixed))

    @functools.cache
    def rest(period: int, stock: tuple[int, ...]) -> float:
        """Return the lowest cost from this period on, with this stock before it."""
        if period not in demand:
            return 0 if not any(stock) else float("inf")
        need = demand[period]
        later = [
            sum(demand[p][n] for p in demand if p >= period) - stock[n]
            for n in range(count)
        ]
        best = float("inf")
        for setups, time, fixed in choices:
            amounts = [
                range(max(0, need[n] - stock[n]), later[n] + 1)
                if setups[n]
                else range(1 if stock[n] >= need[n] else 0)
                for n in range(count)
            ]
            for made in itertools.product(*amounts):
                if sum(made) + time <= capacity[period]:
                    left = tuple(stock[n] + made[n] - need[n] for n in range(count))
                    keep = sum(holding[n] * left[n] for n in range(count))
                    best = min(best, fixed + keep + rest(period + 1, left))
        return best

    return rest(min(demand), (0,) * count)


def test_small():
    model = build_model(SMALL)
    model.solve(solver="CPLEX")
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == pytest.approx(cheapest(SMALL))
    assert cost(SMALL, model.container) == pytest.approx(model.objective_value)


def test_steps():
    """The method for the large instances also finds the best plan here."""
    model = build_model(SMALL)
    bound = relax_and_fix(model, window=2)
    assert bound <= cheapest(SMALL) + 1e-6
    improve(model, rounds=6, families=1, window=3)
    assert model.objective_value == pytest.approx(cheapest(SMALL))
    assert cost(SMALL, model.container) == pytest.approx(model.objective_value)


@pytest.mark.download
def test_data():
    data = load("40_24_10_7")
    assert data.demand.shape == (40, 24)
    assert data.demand.iloc[0, :6].to_list() == [0, 0, 0, 0, 28.1, 32.29]
    assert data.capacity.iloc[0] == 1193.35
    assert data.items.iloc[0].to_list() == ["family-1", 10.94, 25095.77, 422.7]
    assert data.families.iloc[1].to_list() == [86.48, 399876.98]
    sizes = data.items.groupby("family", sort=False).size()
    assert sizes.to_list() == [3, 2, 3, 3, 13, 3, 2, 2, 4, 5]


@pytest.mark.download
@pytest.mark.full_license
def test_miplib():
    """The best known cost is 51,664,409.27. We stop at most 1% above it."""
    data = load("40_24_10_7")
    model = build_model(data)
    bound = relax_and_fix(model)
    assert 50400000 < bound < 51664409.28
    improve(model, rounds=12)
    reference = Bounded(51664409.2721, 52180000, "MIPLIB 2017, cmflsp40-24-10-7")
    total = cost(data, model.container)
    assert reference.matches(total)
    assert total == pytest.approx(model.objective_value)
