from collections import defaultdict
from itertools import combinations

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.diameter_constrained_tree.data_loader import Data, load
from miplib.diameter_constrained_tree.gamspy_model import build_model, get_edges, solve


def get_distances(edges: list[tuple[str, str]], start: str) -> dict[str, int]:
    neighbors = defaultdict(list)
    for one, two in edges:
        neighbors[one].append(two)
        neighbors[two].append(one)
    distances, todo = {start: 0}, [start]
    for vertex in todo:
        for other in neighbors[vertex]:
            if other not in distances:
                distances[other] = distances[vertex] + 1
                todo.append(other)
    return distances


def is_tree(edges: list[tuple[str, str]], vertices: set[str], diameter: int) -> bool:
    """Check that the edges connect all vertices, and that no path is too long."""
    return len(edges) == len(vertices) - 1 and all(
        set(distances := get_distances(edges, start)) == vertices
        and max(distances.values()) <= diameter
        for start in vertices
    )


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)

    edges = get_edges(model)
    costs = {
        frozenset((one, two)): cost
        for one, two, cost in data.edges.itertuples(index=False)
    }
    assert sum(costs[frozenset(edge)] for edge in edges) == reference.value
    vertices = {*data.edges["one"], *data.edges["two"]}
    assert is_tree(edges, vertices, data.diameter)


def test_default_instance():
    check(load(), Proven(381, "CPLEX", integer=True))


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "cost"), [("c_v20_a190_d5", 414), ("s_v40_a100_d5", 729)]
)
def test_published_values(name: str, cost: int):
    check(load(name), Published(cost, "MIPLIB 2017", integer=True))


@pytest.mark.parametrize("diameter", [2, 3, 4, 5])
def test_all_trees(diameter: int):
    """Compare with all trees of a small graph."""
    # The cheapest tree is the long path 1-2-3-4-5-6 with the cost 5.
    pairs = list(combinations(["v1", "v2", "v3", "v4", "v5", "v6"], 2))
    data = Data(
        diameter=diameter,
        edges=pd.DataFrame(pairs, columns=["one", "two"]).assign(
            cost=[1, 5, 7, 9, 6, 1, 4, 8, 5, 1, 6, 7, 1, 3, 1]
        ),
    )
    costs = dict(zip(pairs, data.edges["cost"], strict=True))
    best = min(
        sum(costs[edge] for edge in edges)
        for edges in combinations(pairs, 5)
        if is_tree(list(edges), {"v1", "v2", "v3", "v4", "v5", "v6"}, diameter)
    )
    check(data, Proven(best, "all trees", integer=True))
