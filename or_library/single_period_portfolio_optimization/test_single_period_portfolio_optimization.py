from itertools import combinations

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Proven, Published
from or_library.single_period_portfolio_optimization.data_loader import (
    Data,
    load,
    load_frontier,
    parse,
)
from or_library.single_period_portfolio_optimization.gamspy_model import (
    build_model,
    get_shares,
)


def get_covariance(data: Data) -> np.ndarray:
    """Return the covariances of the returns in percent."""
    size = len(data.assets)
    matrix = np.zeros((size, size))
    for first, second, value in data.correlations.itertuples(index=False):
        matrix[first - 1, second - 1] = value
    deviation = 100 * data.assets["deviation"].to_numpy()
    return matrix * np.outer(deviation, deviation)


def check_portfolio(data: Data, shares: dict[int, float]) -> float:
    """Check the shares without the model, and return the variance."""
    share = np.zeros(len(data.assets))
    share[[asset - 1 for asset in shares]] = list(shares.values())
    assert share.sum() == pytest.approx(1)
    assert share @ data.assets["mean"] == pytest.approx(data.target)
    if data.least:
        assert len(shares) == data.count
        assert min(shares.values()) >= data.least - 1e-6
    return share @ get_covariance(data) @ share


def find_lowest(data: Data) -> float:
    """Return the lowest variance, without the model.

    It tries every set of assets, and in it every set of assets that have exactly the
    smallest share. The best shares of the others solve a system of equations.
    """
    covariance, mean = get_covariance(data), data.assets["mean"].to_numpy()
    best = np.inf
    for picked in combinations(range(len(mean)), data.count):
        for free_count in range(1, data.count + 1):
            for free in map(list, combinations(picked, free_count)):
                share = np.zeros(len(mean))
                share[list(picked)] = data.least
                share[free] = 0
                sums = np.vstack([np.ones(free_count), mean[free]])
                system = np.block(
                    [
                        [2 * covariance[np.ix_(free, free)], sums.T],
                        [sums, np.zeros((2, 2))],
                    ]
                )
                right = [
                    *(-2 * covariance[free] @ share),
                    1 - share.sum(),
                    data.target - share @ mean,
                ]
                share[free] = np.linalg.lstsq(system, right)[0][:free_count]
                if (
                    abs(share.sum() - 1) < 1e-9
                    and abs(share @ mean - data.target) < 1e-9
                    and min(share[list(picked)]) >= data.least - 1e-9
                ):
                    best = min(best, share @ covariance @ share)
    return best


def make_random(seed: int, count: int, least: float) -> Data:
    """Return a problem with 6 assets."""
    random = np.random.default_rng(seed)
    returns = random.normal(size=(12, 6)) + random.normal(size=(12, 1))
    correlation = np.corrcoef(returns, rowvar=False)
    mean = random.uniform(0.01, 0.1, 6)
    return Data(
        pd.DataFrame(
            {
                "asset": range(1, 7),
                "mean": mean,
                "deviation": random.uniform(0.1, 0.4, 6),
            }
        ),
        pd.DataFrame(
            [(i + 1, j + 1, correlation[i, j]) for i in range(6) for j in range(6)],
            columns=["first", "second", "correlation"],
        ),
        float(np.quantile(mean, random.uniform(0.3, 0.8))),
        count,
        least,
    )


def solve(model: gp.Model) -> float:
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("port1-1000-10")
    assert data.assets.head(2).to_numpy().tolist() == [
        [1, 0.001309, 0.043208],
        [2, 0.004177, 0.040258],
    ]
    assert len(data.correlations) == 31 * 31
    pairs = data.correlations.set_index(["first", "second"])["correlation"]
    assert pairs[1, 2] == pairs[2, 1] == 0.562289
    assert (data.count, data.least) == (10, 0.01)
    # The first point is the asset with the best mean return.
    assert load("port1-1").target == data.assets["mean"].max()
    assert load_frontier("port1").iloc[999].tolist() == [0.0068266003, 0.0010585969]


def test_wrong_file():
    assets, correlations = parse("2 0.1 0.2 0.3 0.4 1 1 1 1 2 0.5 2 2 1")
    assert assets.to_numpy().tolist() == [[1, 0.1, 0.2], [2, 0.3, 0.4]]
    assert correlations.to_numpy().tolist() == [
        [1, 1, 1],
        [1, 2, 0.5],
        [2, 2, 1],
        [2, 1, 0.5],
    ]
    with pytest.raises(ValueError, match="number of assets"):
        parse("2 0.1 0.2 0.3 0.4 1 1 1 1 2 0.5 2 2")


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("port1", "isn't a name"),
        ("port1-x", "isn't a name"),
        ("port1-1-2-3", "isn't a name"),
        ("port1-0", "points 1 to 2000"),
        ("port1-2001", "points 1 to 2000"),
        ("port1-1-0", "31 assets"),
        ("port1-1-32", "31 assets"),
    ],
)
def test_wrong_name(name, message):
    with pytest.raises(ValueError, match=message):
        load(name)


# In the first one, fewer or more assets, smaller shares or a higher mean return would
# all give a lower variance.
@pytest.mark.parametrize(
    ("seed", "count", "least"), [(39, 3, 0.1), (2, 4, 0.15), (3, 2, 0.01), (4, 6, 0)]
)
def test_random_problems(seed, count, least):
    data = make_random(seed, count, least)
    model = build_model(data)
    lowest = find_lowest(data)
    assert solve(model) == pytest.approx(lowest, rel=1e-5)
    assert check_portfolio(data, get_shares(model)) == pytest.approx(lowest, rel=1e-5)


@pytest.mark.parametrize(
    "name",
    [
        "port1-1",
        "port1-1000",
        "port1-2000",
        pytest.param("port2-1000", marks=pytest.mark.download),
        pytest.param("port5-1000", marks=pytest.mark.download),
    ],
)
def test_published(name):
    data = load(name)
    file, point = name.split("-")
    # The file has the variances of the returns themselves, not of those in percent.
    variance = 10_000 * load_frontier(file)["variance"][int(point) - 1]
    model = build_model(data)
    reference = Published(variance, "OR-Library, portef1.txt to portef5.txt")
    assert reference.matches(solve(model))
    assert reference.matches(check_portfolio(data, get_shares(model)))


@pytest.mark.parametrize(
    ("name", "variance"),
    [
        ("port1-1000-10", 10.7354335),
        pytest.param("port3-1000-10", 3.2511251, marks=pytest.mark.download),
        pytest.param("port5-1000-10", 3.9203456, marks=pytest.mark.download),
    ],
)
def test_proven(name, variance):
    data = load(name)
    model = build_model(data)
    reference = Proven(variance, "our own solve")
    assert reference.matches(solve(model))
    assert reference.matches(check_portfolio(data, get_shares(model)))


@pytest.mark.download
def test_small_numbers():
    # With returns that aren't in percent, one thread gives 2.8545943 as the optimum.
    model = build_model(load("port2-954-15"))
    options = gp.Options(relative_optimality_gap=0, threads=1)
    model.solve(solver="CPLEX", options=options)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == pytest.approx(2.8513861, rel=1e-6)


def test_no_solution():
    # Only one asset has the best mean return, so ten assets can't reach it.
    model = build_model(load("port1-1-10"))
    model.solve(solver="CPLEX")
    assert model.status in (
        gp.ModelStatus.InfeasibleGlobal,
        gp.ModelStatus.IntegerInfeasible,
    )
