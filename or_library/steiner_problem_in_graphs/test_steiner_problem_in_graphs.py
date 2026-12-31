from itertools import combinations

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Published
from or_library.steiner_problem_in_graphs.data_loader import Data, load, parse
from or_library.steiner_problem_in_graphs.gamspy_model import build_model, get_edges

LARGE = [pytest.mark.download, pytest.mark.full_license]


def check_network(data: Data, edges: list[tuple[int, int]]) -> int:
    """Check that the edges connect all terminals, and return their total cost."""
    cost = {frozenset(edge): c for *edge, c in data.edges.itertuples(index=False)}
    used = {frozenset(edge) for edge in edges}
    seen, waiting = set(), [data.terminals[0]]
    while waiting:
        node = waiting.pop()
        if node not in seen:
            seen.add(node)
            waiting += [other for edge in used if node in edge for other in edge]
    assert seen >= set(data.terminals)
    return sum(cost[edge] for edge in used)


def find_cheapest(data: Data) -> float:
    """Return the lowest cost, without the model.

    It adds every possible set of other nodes, and connects all of them with the
    cheapest tree.
    """
    others = set(range(1, data.nodes + 1)) - set(data.terminals)
    edges = sorted(data.edges.itertuples(index=False), key=lambda edge: edge.cost)
    return min(
        measure_tree({*data.terminals, *extra}, edges)
        for count in range(len(others) + 1)
        for extra in combinations(others, count)
    )


def measure_tree(nodes: set[int], edges: list) -> float:
    """Return the cost of the cheapest tree through the nodes, or infinity."""
    group = {node: node for node in nodes}
    total = 0
    for start, end, cost in edges:
        if start in group and end in group and group[start] != group[end]:
            old, new = group[start], group[end]
            group = {node: new if g == old else g for node, g in group.items()}
            total += cost
    return total if len(set(group.values())) == 1 else float("inf")


def make_random(seed: int) -> Data:
    """Return a graph with 9 nodes, of which 4 must be connected."""
    random = np.random.default_rng(seed)
    pairs = [pair for pair in combinations(range(1, 10), 2) if random.random() < 0.4]
    edges = [(*random.permutation(pair), random.integers(1, 20)) for pair in pairs]
    terminals = random.choice(np.arange(1, 10), 4, replace=False)
    return Data(
        9,
        pd.DataFrame(edges, columns=["start", "end", "cost"]).astype(int),
        sorted(terminals.tolist()),
    )


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("steinb1")
    assert (data.nodes, len(data.edges)) == (50, 63)
    assert data.edges.head(3).to_numpy().tolist() == [[2, 8, 8], [2, 21, 7], [2, 32, 2]]
    assert data.terminals == [12, 22, 24, 27, 34, 35, 37, 48, 49]


def test_many_problems():
    first, second = parse("2 2 1 1 2 5 2 1 2 3 1 2 3 7 2 3 2", many=True)
    assert first.edges.to_numpy().tolist() == [[1, 2, 5]]
    assert (first.nodes, first.terminals) == (2, [1, 2])
    assert second.edges.to_numpy().tolist() == [[2, 3, 7]]
    assert (second.nodes, second.terminals) == (3, [2, 3])


@pytest.mark.parametrize(
    ("text", "message"),
    [("2 1 1 2 5 2 1", "fewer numbers"), ("2 1 1 2 5 2 1 2 9", "more numbers")],
)
def test_wrong_file(text, message):
    with pytest.raises(ValueError, match=message):
        parse(text)


def test_wrong_name():
    with pytest.raises(ValueError, match="steinb1-2 isn't"):
        load("steinb1-2")


@pytest.mark.download
@pytest.mark.parametrize("name", ["dv80", "dv80-0", "dv80-101", "dv80-x"])
def test_wrong_number(name):
    with pytest.raises(ValueError, match=f"{name} isn't"):
        load(name)


@pytest.mark.parametrize("seed", [500, 502, 504, 507])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    cheapest = find_cheapest(data)
    assert solve(model) == pytest.approx(cheapest)
    assert check_network(data, get_edges(model)) == cheapest


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("steinb1", 82),
        pytest.param("steinb18", 218, marks=LARGE),
        pytest.param("steinc2", 144, marks=LARGE),
        pytest.param("steine1", 111, marks=LARGE),
        pytest.param("dv80-2", 4310, marks=LARGE),
    ],
)
def test_published(name, value):
    data = load(name)
    model = build_model(data)
    reference = Published(value, "SteinLib, test sets B, C, E and I080", integer=True)
    assert reference.matches(solve(model))
    assert check_network(data, get_edges(model)) == value


def test_whole_edges():
    # Each of the nodes 2, 3 and 4 leads to two of the terminals 5, 6 and 7. With half
    # of each edge, the cost would be only 4.5.
    pairs = [(1, 2), (1, 3), (1, 4), (2, 5), (2, 6), (3, 5), (3, 7), (4, 6), (4, 7)]
    edges = pd.DataFrame(pairs, columns=["start", "end"]).assign(cost=1)
    data = Data(7, edges, [1, 5, 6, 7])
    assert find_cheapest(data) == 5
    assert solve(build_model(data)) == pytest.approx(5)
