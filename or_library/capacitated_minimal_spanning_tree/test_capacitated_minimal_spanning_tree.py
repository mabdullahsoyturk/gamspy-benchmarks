from itertools import product

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from or_library.capacitated_minimal_spanning_tree.data_loader import (
    Data,
    load,
    make_data,
    names,
    parse,
)
from or_library.capacitated_minimal_spanning_tree.gamspy_model import (
    build_model,
    get_links,
)


def check_tree(data: Data, links: list[tuple[int, int]]) -> int:
    """Check the tree without the model, and return its total cost."""
    demand = dict(zip(data.places["place"], data.places["demand"], strict=True))
    parent = {j: i for i, j in links}
    assert len(links) == len(parent)
    assert parent.keys() == demand.keys() - {0}
    loads = dict.fromkeys(demand, 0)
    for place in parent:
        branch, steps = place, 0
        while parent[branch] != 0:
            branch, steps = parent[branch], steps + 1
            assert steps < len(demand), "There is a circle without the center"
        loads[branch] += demand[place]
    assert max(loads.values()) <= data.capacity
    costs = {(row.start, row.end): row.cost for row in data.costs.itertuples()}
    return sum(costs[link] for link in links)


def find_cheapest(data: Data) -> float:
    """Return the lowest cost, by trying all ways to choose a parent for each place."""
    demand = data.places["demand"].tolist()
    costs = {(row.start, row.end): row.cost for row in data.costs.itertuples()}
    size = len(demand)
    best = float("inf")
    for parents in product(range(size), repeat=size - 1):
        parent = [0, *parents]
        cost = sum(costs.get((parent[j], j), best) for j in range(1, size))
        if cost >= best:
            continue
        loads = [0] * size
        for place in range(1, size):
            branch = place
            for _ in range(size):
                if parent[branch] == 0:
                    break
                branch = parent[branch]
            else:
                break
            loads[branch] += demand[place]
        else:
            if max(loads) <= data.capacity:
                best = cost
    return best


def make_random(seed: int) -> Data:
    """Return a small problem with 5 or 6 customers."""
    random = np.random.default_rng(seed)
    size = int(random.integers(6, 8))
    demands = random.integers(1, 10, size - 1).tolist()
    capacity = int(random.integers(max(demands), max(sum(demands) // 2, 12) + 1))
    half = np.triu(random.integers(1, 30, (size, size)), 1)
    # The center is farther away, so that it's better to share connections to it.
    half[:, -1] += 10
    return make_data(demands, (half + half.T).tolist(), capacity)


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("tc40-1-10")
    assert data.capacity == 10
    assert data.places["demand"].tolist() == [0] + [1] * 40
    costs = data.costs.set_index(["start", "end"])["cost"]
    assert len(costs) == 41 * 40
    assert costs[1, 2] == costs[2, 1] == 31
    # The last row and column of the file are for the center.
    assert (costs[0, 1], costs[0, 39], costs[0, 40]) == (22, 50, 42)


def test_columns():
    # The numbers have four characters, so there isn't always a space in between.
    text = "   1   3\n1000  50\n  501000\n"
    assert parse(text) == ([1], [[1000, 50], [50, 1000]])
    # A number after the costs is ignored.
    assert parse(text + " 597\n") == parse(text)
    with pytest.raises(ValueError, match="header"):
        parse(text + " 597 597\n")


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("tc40-1", "name"),
        ("tc40-1-x", "name"),
        ("tc40-1-0", "capacity"),
        ("te40-7-10", "directions"),
    ],
)
def test_wrong_problem(name, message):
    with pytest.raises(ValueError, match=message):
        load(name)


@pytest.mark.parametrize("seed", [3002, 3009])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    cheapest = find_cheapest(data)
    assert solve(model) == pytest.approx(cheapest)
    assert check_tree(data, get_links(model)) == cheapest


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("tc40-1-10", Proven(498, "our own solve", integer=True)),
        pytest.param(
            "tc80-2-20",
            Published(820, "Uchoa et al. (2008), Table 5", integer=True),
            marks=pytest.mark.full_license,
        ),
        pytest.param(
            "cm50r4-800",
            Published(471, "Uchoa et al. (2008), Table 5", integer=True),
            marks=pytest.mark.download,
        ),
    ],
)
def test_reference(name, reference):
    data = load(name)
    model = build_model(data)
    assert reference.matches(solve(model))
    assert reference.matches(check_tree(data, get_links(model)))


def test_names():
    assert len(names()) == 49
    assert {"tc40-1", "tc40-10", "te160-1", "cm200r5"} <= set(names())


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "first", "total"),
    [("cm50r4-800", [82, 36, 9], 2646), ("cm100r1-800", [69, 21, 38], 4864)],
)
def test_demands(name, first, total):
    demand = load(name).places["demand"].tolist()
    assert sum(demand) == total
    assert demand[:4] == [0, *first]


def test_full_branch():
    # Two demands that add up to the capacity can share a connection to the center.
    costs = [[0, 1, 9], [1, 0, 10], [9, 10, 0]]
    assert solve(build_model(make_data([5, 5], costs, 10))) == pytest.approx(10)
    assert solve(build_model(make_data([5, 6], costs, 10))) == pytest.approx(19)
    with pytest.raises(ValueError, match="positive"):
        make_data([5, 0], costs, 10)
