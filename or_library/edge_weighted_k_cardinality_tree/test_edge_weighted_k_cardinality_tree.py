from itertools import combinations

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Proven, Published
from or_library.edge_weighted_k_cardinality_tree.data_loader import Data, load, parse
from or_library.edge_weighted_k_cardinality_tree.gamspy_model import (
    build_model,
    get_edges,
)

OPTIMAL = "Chimani et al., optimal solutions for KCTLIB"
LARGE = [pytest.mark.download, pytest.mark.full_license]


def is_tree(edges: list[tuple[int, int]]) -> bool:
    """Check that the edges are connected and have one node more than edges."""
    reached = set(edges[0])
    for _ in edges:
        for edge in edges:
            if reached & set(edge):
                reached |= set(edge)
    nodes = {node for edge in edges for node in edge}
    return reached == nodes and len(nodes) == len(edges) + 1


def check_tree(data: Data, edges: list[tuple[int, int]]) -> float:
    """Check the tree without the model, and return its total weight."""
    assert len(edges) == data.size
    assert is_tree(edges)
    # All edges lead away from the root, so no two of them lead to the same node.
    assert len({end for _, end in edges}) == len(edges)
    weights = {frozenset((a, b)): w for a, b, w in data.edges.itertuples(index=False)}
    return sum(weights[frozenset(edge)] for edge in edges)


def find_lightest(data: Data) -> float:
    """Return the lowest weight, by trying all ways to choose the edges."""
    rows = list(data.edges.itertuples(index=False, name=None))
    return min(
        (
            sum(w for _, _, w in chosen)
            for chosen in combinations(rows, data.size)
            if is_tree([(a, b) for a, b, _ in chosen])
        ),
        default=float("inf"),
    )


def make_random(seed: int) -> Data:
    """Return a small graph with 8 nodes. It doesn't have to be connected."""
    random = np.random.default_rng(seed)
    pairs = list(combinations(range(1, 9), 2))
    chosen = random.choice(len(pairs), int(random.integers(8, 14)), replace=False)
    rows = [(*pairs[k], int(random.integers(0, 20))) for k in sorted(chosen)]
    return Data(
        int(random.integers(2, 7)),
        list(range(1, 9)),
        pd.DataFrame(rows, columns=["start", "end", "weight"]),
    )


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("example-6")
    assert (data.size, len(data.nodes), len(data.edges)) == (6, 12, 20)
    assert data.edges.iloc[0].tolist() == [1, 2, 51]


def test_example():
    data = load("example-6")
    model = build_model(data)
    reference = Proven(89, "our own solve", integer=True)
    assert reference.matches(solve(model))
    assert reference.matches(check_tree(data, get_edges(model)))
    assert reference.matches(find_lightest(data))


@pytest.mark.download
def test_parser_with_original():
    data = load("g25-4-01-20")
    assert (data.size, len(data.nodes), len(data.edges)) == (20, 25, 50)
    assert data.edges.iloc[0].tolist() == [1, 18, 11]
    assert data.edges.iloc[1].tolist() == [1, 17, 14]


@pytest.mark.parametrize(
    "name", ["example", "example-x", "example-0", "example-12", "g25-4-09-20"]
)
def test_wrong_name(name):
    with pytest.raises(ValueError, match="edges"):
        load(name)


def test_wrong_file():
    assert len(parse("3 2 1 2 5 2 3 4", 2).edges) == 2
    with pytest.raises(ValueError, match="header"):
        parse("3 2 1 2 5", 2)


@pytest.mark.parametrize("seed", [3000, 3010])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    lightest = find_lightest(data)
    assert solve(model) == pytest.approx(lightest)
    assert check_tree(data, get_edges(model)) == lightest


@pytest.mark.parametrize(
    ("name", "value"),
    [
        pytest.param("g25-4-01-20", 219, marks=pytest.mark.download),
        pytest.param("steinc5-250", 5942, marks=LARGE),
        pytest.param("g400-4-01-200", 4086, marks=LARGE),
    ],
)
def test_optimal_value(name, value):
    data = load(name)
    model = build_model(data)
    reference = Published(value, OPTIMAL, integer=True)
    assert reference.matches(solve(model))
    assert reference.matches(check_tree(data, get_edges(model)))
