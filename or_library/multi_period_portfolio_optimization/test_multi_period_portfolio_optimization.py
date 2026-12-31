from dataclasses import replace
from itertools import combinations, product

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Proven
from or_library.multi_period_portfolio_optimization.data_loader import (
    COLUMNS,
    Data,
    load,
    parse,
)
from or_library.multi_period_portfolio_optimization.gamspy_model import (
    build_model,
    get_units,
)


def get_covariance(data: Data) -> np.ndarray:
    """Return the covariances of the returns in percent."""
    size = len(data.assets)
    matrix = np.zeros((size, size))
    first, second, value = data.correlations.to_numpy().T
    matrix[first.astype(int) - 1, second.astype(int) - 1] = value
    deviation = 100 * data.assets["deviation"].to_numpy()
    return matrix * np.outer(deviation, deviation)


def check_portfolio(data: Data, chosen: dict[int, float]) -> float:
    """Check the new portfolio without the model, and return its variance."""
    assets = data.assets
    units = assets["asset"].map(chosen).fillna(0).to_numpy()
    change = units - assets["held"].to_numpy()
    change[abs(change) < 1e-4] = 0
    bought, sold = change > 0, change < 0
    size = abs(change)
    assert (size[bought] >= assets["least_buy"][bought] - 1e-3).all()
    assert (size[bought] <= assets["most_buy"][bought] + 1e-3).all()
    assert (size[sold] >= assets["least_sell"][sold] - 1e-3).all()
    assert (size[sold] <= assets["most_sell"][sold] + 1e-3).all()
    cost = (assets["fixed_buy"] + assets["unit_buy"] * size)[bought].sum()
    cost += (assets["fixed_sell"] + assets["unit_sell"] * size)[sold].sum()
    assert cost <= data.budget + 1e-2
    worth = assets["price"].to_numpy() * units
    money = (assets["price"] * assets["held"]).sum() + data.cash
    assert worth.sum() + cost == pytest.approx(money)
    assert worth @ assets["mean"] >= data.target * worth.sum() - 1e-5 * money
    assert len(chosen) <= data.count
    share = worth / money
    return share @ get_covariance(data) @ share


def find_lowest(data: Data) -> float:
    """Return the lowest variance, without the model.

    For each asset, it tries four cases: no trade, buy, sell a part, and sell all. The
    rest is a quadratic problem with a few linear limits. Its best point is where some
    of these limits are met exactly, so the search tries all sets of limits.
    """
    assets, covariance = data.assets, get_covariance(data)
    held, price = assets["held"].to_numpy(), assets["price"].to_numpy()
    money = price @ held + data.cash
    best = np.inf
    for cases in product(("keep", "buy", "sell", "clear"), repeat=len(assets)):
        parts = [
            (k, "buy" if case == "buy" else "sell", case == "clear")
            for k, case in enumerate(cases)
            if case != "keep"
        ]
        kept = sum(
            case == "buy" or (case != "clear" and held[k] > 0)
            for k, case in enumerate(cases)
        )
        if kept > data.count:
            continue
        if not parts:
            worth = price * held
            if data.cash == 0 and worth @ assets["mean"] >= data.target * money:
                share = worth / money
                best = min(best, share @ covariance @ share)
            continue
        trades = [assets.iloc[k] for k, _, _ in parts]
        sign = np.array([1.0 if way == "buy" else -1.0 for _, way, _ in parts])
        unit = np.array(
            [t[f"unit_{way}"] for t, (_, way, _) in zip(trades, parts, strict=True)]
        )
        fixed = sum(
            t[f"fixed_{way}"] for t, (_, way, _) in zip(trades, parts, strict=True)
        )
        # The shares are start + move @ amounts.
        start = price * held / money
        move = np.zeros((len(assets), len(parts)))
        for column, (k, _, _) in enumerate(parts):
            move[k, column] = sign[column] * price[k] / money
        equal = [(move.sum(axis=0) + unit / money, 1 - fixed / money - start.sum())]
        excess = assets["mean"].to_numpy() - data.target
        limits = [(unit / money, (data.budget - fixed) / money)]
        limits.append((-excess @ move, excess @ start))
        for column, (t, (k, way, clear)) in enumerate(zip(trades, parts, strict=True)):
            row = np.eye(len(parts))[column] / 100
            low, high = t[f"least_{way}"], t[f"most_{way}"]
            if clear:
                equal.append((row, held[k] / 100))
            limits += [(-row, -low / 100), (row, high / 100)]
        best = min(best, solve_small(start, move, covariance, equal, limits))
    return best


def solve_small(start, move, covariance, equal, limits) -> float:
    """Minimize the variance of start + move @ x by trying all sets of met limits."""
    size, best = move.shape[1], np.inf
    square, line = 2 * move.T @ covariance @ move, 2 * move.T @ covariance @ start
    for count in range(max(size - len(equal), 0) + 1):
        for met in combinations(limits, count):
            rows = np.array([row for row, _ in [*equal, *met]])
            right = np.array([value for _, value in [*equal, *met]])
            zeros = np.zeros((len(rows), len(rows)))
            system = np.block([[square, rows.T], [rows, zeros]])
            x = np.linalg.lstsq(system, np.concatenate([-line, right]))[0][:size]
            if np.allclose(rows @ x, right, atol=1e-8) and all(
                row @ x <= value + 1e-8 for row, value in limits
            ):
                share = start + move @ x
                best = min(best, share @ covariance @ share)
    return best


def make_random(seed: int) -> Data:
    """Return a problem with 4 assets, of which the current portfolio has 2."""
    random = np.random.default_rng(seed)
    returns = random.normal(size=(12, 4)) + random.normal(size=(12, 1))
    correlation = np.corrcoef(returns, rowvar=False)
    trades = pd.DataFrame(random.integers(1, 10, (4, 10)), columns=COLUMNS).astype(
        float
    )
    trades["price"] = random.integers(10, 60, 4)
    trades["held"] = [*random.integers(20, 60, 2), 0, 0]
    trades["unit_buy"] = trades["unit_sell"] = trades["price"] / 200
    trades["most_buy"] = random.integers(20, 90, 4)
    trades["most_sell"] = trades["held"]
    mean = random.uniform(0.001, 0.01, 4)
    returns = pd.DataFrame(
        {"asset": range(1, 5), "mean": mean, "deviation": random.uniform(0.02, 0.06, 4)}
    )
    pairs = [(i + 1, j + 1, correlation[i, j]) for i in range(4) for j in range(4)]
    return Data(
        pd.concat([returns, trades], axis=1),
        pd.DataFrame(pairs, columns=["first", "second", "correlation"]),
        int(random.integers(2, 4)),
        float(random.integers(15, 60)),
        float(random.choice([-200, 0, 0, 300])),
        float(np.quantile(mean, random.uniform(0.2, 0.7))),
    )


def solve(model: gp.Model) -> float:
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("portreb1")
    assert (len(data.assets), data.count) == (31, 10)
    assert (data.budget, data.cash) == (3554, 0)
    assert data.assets.iloc[2].tolist() == [
        *(3, 0.001487, 0.041342),
        *(71, 119, 142, 172, 0.355, 0.355, 11, 10, 73, 119),
    ]
    third = data.assets.iloc[2]
    assert (third["fixed_buy"], third["fixed_sell"]) == (142, 172)
    assert (third["least_buy"], third["least_sell"]) == (11, 10)
    assert (third["most_buy"], third["most_sell"]) == (73, 119)
    assert len(data.correlations) == 31 * 31
    # The default target is the mean return of the current portfolio.
    worth = data.assets["price"] * data.assets["held"]
    assert data.target * worth.sum() == pytest.approx(worth @ data.assets["mean"])
    assert load("portreb1-0.005").target == 0.005


def test_wrong_file():
    text = "1 1 5 0 10 20 1 2 3 4 5 6 7 8 0.1 0.2 1 1 1"
    assert parse(text).assets.iloc[0].tolist() == [
        *(1, 0.1, 0.2),
        *(10, 20, 1, 2, 3, 4, 5, 6, 7, 8),
    ]
    with pytest.raises(ValueError, match="number of assets"):
        parse(text + " 1")


# Together, these problems catch a model without any one of its rules.
@pytest.mark.parametrize("seed", [500, 501, 502])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    lowest = find_lowest(data)
    assert solve(model) == pytest.approx(lowest, rel=1e-5)
    assert check_portfolio(data, get_units(model)) == pytest.approx(lowest, rel=1e-4)


@pytest.mark.parametrize(
    ("name", "variance"),
    [
        ("portreb1", 7.0443945),
        pytest.param("portreb2", 1.6594438, marks=pytest.mark.download),
        pytest.param("portreb4-0.005", 3.0375602, marks=pytest.mark.download),
    ],
)
def test_proven(name, variance):
    data = load(name)
    model = build_model(data)
    reference = Proven(variance, "our own solve, with two scales of the variance")
    assert reference.matches(solve(model))
    assert reference.matches(check_portfolio(data, get_units(model)))


def test_other_scale():
    """The result must not depend on the size of the numbers in the solver."""
    data = load("portreb1")
    larger = data.assets.assign(deviation=10 * data.assets["deviation"])
    variance = solve(build_model(replace(data, assets=larger)))
    assert variance / 100 == pytest.approx(solve(build_model(data)), rel=1e-5)


def test_no_solution():
    model = build_model(load("portreb1-0.007"))
    model.solve(solver="CPLEX")
    assert model.status in (
        gp.ModelStatus.InfeasibleGlobal,
        gp.ModelStatus.IntegerInfeasible,
    )
