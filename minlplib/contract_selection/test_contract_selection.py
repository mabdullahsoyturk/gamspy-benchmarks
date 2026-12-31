from dataclasses import replace

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.contract_selection.data_loader import Data, load
from minlplib.contract_selection.gamspy_model import (
    BULK,
    DISCOUNT,
    FIXED,
    build_model,
    income,
    solve,
)

PROFIT = {
    "procurement2mot": 212.0707488,
    "procurement1mot": 291.5416577,
    "procurement1large": 3802.179749,
}


def follow_plan(data: Data, values: dict[str, dict]) -> float:
    """Check a plan and return its average profit."""
    periods, scenarios = list(data.supply.columns), list(data.price_error.columns)
    recipes = data.recipes.set_index(["process", "chemical"])["amount"].unstack(
        "chemical"
    )
    recipes = recipes.fillna(0)
    profit = 0
    bought = {}
    for c in data.supply.index:
        price, least = data.contract_price[c], data.contract_amount[c]
        ends = {}
        for t in periods:
            first, rest = values["first_part"][c, t], values["rest"][c, t]
            small, large = values["small_amount"][c, t], values["large_amount"][c, t]
            if rest > 1e-6:
                assert first == pytest.approx(DISCOUNT["from"] * least)
            assert first <= DISCOUNT["from"] * least + 1e-6
            assert small <= BULK["from"] * least + 1e-6
            assert large < 1e-6 or large >= BULK["from"] * least - 1e-6
            fixed = {
                n: values["fixed_amount"][c, t, str(n)]
                for n in FIXED.index
                if values["fixed_amount"].get((c, t, str(n)), 0) > 1e-6
            }
            kinds = [first + rest > 1e-6, small > 1e-6, large > 1e-6]
            assert sum(kinds) + len(fixed) <= 1
            for n, amount in fixed.items():
                assert amount >= n * FIXED.loc[n, "least"] * least - 1e-6
                assert int(t) >= n
                assert not any(int(t) - n < end < int(t) for end in ends)
                ends[int(t)] = n
                profit -= price * FIXED.loc[n, "price"] * amount
            profit -= price * (
                DISCOUNT["price"][0] * first + DISCOUNT["price"][1] * rest
            )
            profit -= price * (BULK["price"][0] * small + BULK["price"][1] * large)
            bought[c, t] = first + rest + small + large + sum(fixed.values())
    sales = np.array(
        [[values["sales"][c, t] for t in periods] for c in data.products.index]
    )
    for column in sales.T:
        earned = income(data, column)[0]
        profit += (earned + data.price_error.mean(axis=1) * column).sum()
    for s in scenarios:
        for t in periods:
            for c in recipes.columns:
                stock = values["stock"][c, t, s]
                assert -1e-6 <= stock <= data.stock_limit.get(c, 0) + 1e-6
                change = stock
                if t != periods[0]:
                    change -= values["stock"][c, str(int(t) - 1), s]
                used = sum(
                    recipes.loc[p, c] * values["run"][p, t, s] for p in recipes.index
                )
                arrives = 0
                if c in data.supply.index:
                    market = values["market"][c, t, s]
                    arrives = market + bought[c, t]
                    assert arrives <= data.supply.loc[c, t] + 1e-5
                    profit -= (
                        data.spot_price.loc[(c, int(t)), s] * market / len(scenarios)
                    )
                sold = values["sales"][c, t] if c in data.products.index else 0
                assert change + used + sold == pytest.approx(arrives, abs=1e-5)
                profit -= data.stock_cost * stock / len(scenarios)
            for p in recipes.index:
                run = values["run"][p, t, s]
                assert run <= data.capacity[p] + 1e-6
                profit -= data.operating_cost.loc[p, t] * run / len(scenarios)
    return profit


def get_plan(model: gp.Model) -> dict[str, dict]:
    names = ["run", "stock", "market", "sales", "first_part", "rest"]
    names += ["small_amount", "large_amount", "fixed_amount"]
    return {name: model.container[name].toDict() for name in names}


@pytest.mark.parametrize(
    "name",
    [
        "procurement2mot",
        "procurement1mot",
        pytest.param("procurement1large", marks=pytest.mark.full_license),
    ],
)
def test_contract_selection(name: str):
    data = load(name)
    model = build_model(data)
    profit, bound = solve(model, data)
    assert Published(PROFIT[name], f"MINLPLib, {name}").matches(profit)
    assert profit == pytest.approx(PROFIT[name], rel=2e-7)
    assert PROFIT[name] <= bound <= PROFIT[name] * (1 + 2e-7)
    assert follow_plan(data, get_plan(model)) == pytest.approx(profit, rel=1e-6)


def test_one_contract():
    # Two contracts at once never pay with these prices, so try to sign two.
    data = load("procurement2mot")
    model = build_model(data)
    m = model.container
    m["discount"].lo["A", "1"] = 1
    m["small_bulk"].lo["A", "1"] = 1
    with pytest.raises(RuntimeError, match="No solution"):
        solve(model, data)


@pytest.mark.parametrize("name", ["supply", "contract_amount"])
def test_limits(name: str):
    # In the published instances, the supply is large enough, and contracts for more
    # than one period need so much that they can't overlap. So halve these numbers.
    data = load("procurement2mot")
    data = replace(data, **{name: getattr(data, name) / 2})
    model = build_model(data)
    profit, _ = solve(model, data)
    assert abs(profit - PROFIT["procurement2mot"]) > 1
    assert follow_plan(data, get_plan(model)) == pytest.approx(profit, rel=1e-6)


def test_income():
    # Products C and D sell 4 units, so the prices can be computed by hand.
    sales = np.array([4.0, 8.0])
    value, slope = income(load("procurement2mot"), sales)
    assert value == pytest.approx([20, 42])
    assert slope == pytest.approx([20 / 8, 42 / 24])
    data = load("procurement1mot")
    value, slope = income(data, np.array([4.0, 5.0]))
    assert value == pytest.approx([4 * (np.log(9) + 2) / 0.7, 5 * (np.log(9) + 3)])
    more = income(data, np.array([4.0, 5.0]) + 1e-6)[0]
    assert (more - value) / 1e-6 == pytest.approx(slope, rel=1e-4)


def test_data():
    # The sums of the numbers in the source files
    small, large = load("procurement2mot"), load("procurement1large")
    for data, prices, errors, costs, supply, recipes, capacity in [
        (small, 229.187541, 9.629333, 3.99, 360, -0.11, 185),
        (large, 1863.5627, 173.9224, 230.3, 12184, -0.415, 15105),
    ]:
        assert data.spot_price.to_numpy().sum() == pytest.approx(prices)
        assert data.price_error.to_numpy().sum() == pytest.approx(errors)
        assert data.operating_cost.to_numpy().sum() == pytest.approx(costs)
        assert data.supply.to_numpy().sum() == supply
        assert data.recipes["amount"].sum() == pytest.approx(recipes)
        assert data.capacity.sum() == capacity
        # Each process has one main product.
        main = data.recipes["amount"] == -1
        assert data.recipes.loc[main, "process"].to_list() == list(data.capacity.index)
    assert large.products.sum().to_list() == pytest.approx(
        [342.3662, 34.7043, 751.7248, -44.2667, 14.5626]
    )
