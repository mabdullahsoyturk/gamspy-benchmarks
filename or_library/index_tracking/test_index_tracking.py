from itertools import combinations, product

import gamspy as gp
import numpy as np
import pytest

from common import instances
from common.reference import Published
from or_library.index_tracking.data_loader import HERE, Data, build_problem, load, parse
from or_library.index_tracking.gamspy_model import build_model, get_shares

SOURCE = "Mezali (2013), Table 3.4"


def get_returns(data: Data) -> tuple[np.ndarray, np.ndarray]:
    """Return the returns of the stocks (a row for each week) and of the index."""
    table = data.returns.pivot(index="week", columns="stock", values="return")
    return table.to_numpy(), data.index["return"].to_numpy()


def check_portfolio(data: Data, shares: dict[int, float]) -> float:
    """Check the new portfolio without the model, and return its mean difference."""
    share = data.stocks["stock"].map(shares).fillna(0).to_numpy()
    size = abs(share - data.stocks["held"].to_numpy())
    # Tiny trades come from the tolerances of the solver.
    size[size < 1e-7] = 0
    fixed = data.fixed_cost / data.money
    cost = data.unit_cost * size.sum() + fixed * (size > 0).sum()
    paid = 1 - share.sum()
    assert paid <= data.budget + 1e-6
    # The rules also allow to pay the fixed cost for a trade of size zero.
    empty = round((paid - cost) / fixed)
    assert 0 <= empty <= len(share)
    assert paid == pytest.approx(cost + empty * fixed, abs=1e-6)
    assert len(shares) == data.count
    assert min(shares.values()) >= data.least - 1e-6
    returns, index = get_returns(data)
    return abs(returns @ share / (1 - data.budget) - index).mean()


def find_lowest(data: Data) -> float:
    """Return the lowest mean difference, without the model.

    For each stock, it tries four cases: no trade, buy, sell a part, and sell all. The
    rest is a linear problem for the new shares. Its best point is where enough limits
    are met exactly or enough weeks have no difference, so the search tries all sets.
    """
    held = data.stocks["held"].to_numpy()
    returns, index = get_returns(data)
    returns = returns / (1 - data.budget)
    fixed = data.fixed_cost / data.money
    size, best = len(held), np.inf
    unit = np.eye(size)
    for cases in product(("keep", "buy", "sell", "clear"), repeat=size):
        kept = [
            case == "buy" or (case != "clear" and held[k] > 0)
            for k, case in enumerate(cases)
        ]
        if sum(kept) != data.count:
            continue
        # The cost is constant + sign @ share.
        sign = data.unit_cost * np.array(
            [{"keep": 0, "buy": 1}.get(case, -1) for case in cases]
        )
        constant = fixed * (size - cases.count("keep")) - sign @ held
        equal = [(1 + sign, 1 - constant)]
        limits = [(sign, data.budget - constant)]
        for k, case in enumerate(cases):
            if case == "keep":
                equal.append((unit[k], held[k]))
            elif not kept[k]:
                equal.append((unit[k], 0))
            elif case == "buy":
                limits.append((-unit[k], -held[k]))
            else:
                limits.append((unit[k], held[k]))
            if kept[k]:
                limits.append((-unit[k], -data.least))
        lines = limits + list(zip(returns, index, strict=True))
        for met in combinations(lines, max(size - len(equal), 0)):
            rows, right = zip(*equal, *met, strict=True)
            share = np.linalg.lstsq(np.array(rows), np.array(right))[0]
            if np.allclose(np.array(rows) @ share, right, atol=1e-9) and all(
                row @ share <= value + 1e-9 for row, value in limits
            ):
                best = min(best, abs(returns @ share - index).mean())
    return best


def make_random(seed: int) -> Data:
    """Return a problem with 4 stocks and 5 weeks. The new portfolio has 2 stocks."""
    random = np.random.default_rng(seed)
    steps = random.normal(0, 0.03, (5, 5))
    steps[0] = random.dirichlet(np.ones(4)) @ steps[1:]
    prices = 50 * np.exp(np.cumsum(np.hstack([np.zeros((5, 1)), steps]), axis=1))
    budget = float(random.uniform(0.003, 0.015))
    data = build_problem(prices, budget, count=2)
    return Data(
        *(data.stocks, data.returns, data.index, data.money, budget, 2),
        least=float(random.uniform(0.01, 0.3)),
        fixed_cost=float(random.uniform(0, 2000)),
    )


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    prices = parse(instances.locate(HERE, "indtrack1").read_text())
    assert prices.shape == (32, 291)
    assert prices[0, :2].tolist() == [8749.31759356, 8713.53262793]
    assert prices[31, -1] == 28.31201398


def test_numbers_of_the_source():
    data = load("indtrack1-0.0025")
    assert len(data.index) == 145
    assert (data.count, data.least, data.budget) == (10, 0.01, 0.0025)
    assert (data.unit_cost, data.fixed_cost) == (0.01, 100)
    with pytest.raises(ValueError, match="no cost limit"):
        load("indtrack1")


def test_one_more_stock():
    assert parse("1 1 100 110 5 6").tolist() == [[100, 110], [5, 6]]
    # The first line can be wrong by one stock.
    assert parse("1 1 100 110 5 6 7 8").shape == (3, 2)
    with pytest.raises(ValueError, match="number of stocks"):
        parse("1 1 100 110 5 6 7 8 9 10")


def test_current_portfolio():
    prices = np.array([[100, 110, 121], [10, 10, 20], [50, 50, 50], [1, 2, 1]])
    data = build_problem(prices, budget=0.01, count=2)
    # Both stocks were worth 500,000 in week 0. Then the first one doubled.
    assert data.money == pytest.approx(1_500_000)
    assert data.stocks["held"].tolist() == pytest.approx([2 / 3, 1 / 3, 0])
    returns, index = get_returns(data)
    assert index == pytest.approx(100 * np.log([1.1, 1.1]))
    assert returns[:, 0] == pytest.approx([0, 100 * np.log(2)])


# Together, these problems catch a model without any one of its rules.
@pytest.mark.parametrize("seed", [503, 505, 506])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    lowest = find_lowest(data)
    assert solve(model) == pytest.approx(lowest, rel=1e-5)
    assert check_portfolio(data, get_shares(model)) == pytest.approx(lowest, rel=1e-4)


@pytest.mark.parametrize(
    ("name", "difference"),
    [
        ("indtrack1-0.0025", 0.975),
        ("indtrack1-0.005", 0.687),
        pytest.param("indtrack2-0.0025", 1.054, marks=pytest.mark.download),
        pytest.param("indtrack4-0.0025", 0.773, marks=pytest.mark.download),
    ],
)
def test_published(name, difference):
    data = load(name)
    model = build_model(data)
    # The source gives three decimals of the percentage.
    assert Published(difference, SOURCE).matches(round(solve(model), 3))
    checked = check_portfolio(data, get_shares(model))
    assert checked == pytest.approx(model.objective_value, rel=1e-5)
