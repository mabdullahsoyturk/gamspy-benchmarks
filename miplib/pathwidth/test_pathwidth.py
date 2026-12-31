from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.pathwidth.data_loader import Edges, load
from miplib.pathwidth.gamspy_model import build_model, get_order, solve

RING = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (1, 6)]
TREE = [(1, 2), (1, 3), (1, 4), (2, 5), (2, 6), (3, 7), (3, 8), (4, 9), (4, 10)]
GRID = [
    edge
    for vertex in range(1, 10)
    for edge in ((vertex, vertex + 1), (vertex, vertex + 3))
    if edge[1] <= 9 and not (edge[1] == vertex + 1 and vertex % 3 == 0)
]
COMPLETE = list(combinations(range(1, 6), 2))


def get_neighbors(edges: Edges) -> dict[int, set[int]]:
    neighbors = {vertex: set() for edge in edges for vertex in edge}
    for one, two in edges:
        neighbors[one].add(two)
        neighbors[two].add(one)
    return neighbors


def get_width(edges: Edges, order: list[int]) -> int:
    """Count the open vertices after each step."""
    neighbors = get_neighbors(edges)
    return max(
        sum(bool(neighbors[vertex] - set(order[:step])) for vertex in order[:step])
        for step in range(1, len(order) + 1)
    )


def compute_pathwidth(edges: Edges) -> int:
    """Compute the best width for each set of vertices that comes first."""
    neighbors = get_neighbors(edges)
    best = {frozenset(): 0}
    for size in range(1, len(neighbors) + 1):
        for first in map(frozenset, combinations(neighbors, size)):
            is_open = sum(bool(neighbors[vertex] - first) for vertex in first)
            best[first] = max(is_open, min(best[first - {last}] for last in first))
    return best[frozenset(neighbors)]


@pytest.mark.parametrize(
    ("edges", "width"),
    [(TREE, 2), (RING, 2), (GRID, 3), (COMPLETE, 4), (load("myciel3"), 5)],
)
def test_pathwidth(edges: Edges, width: int):
    assert compute_pathwidth(edges) == width
    check(edges, Proven(width, "all sets of vertices", integer=True))


@pytest.mark.full_license
def test_myciel4():
    # CPLEX finds the published value quickly. The proof takes longer.
    model = build_model(load("myciel4"))
    solve(model, time_limit=20)
    reference = Published(10, "MIPLIB 2017, pw-myciel4", integer=True)
    check_order(load("myciel4"), model, reference)


def check(edges: Edges, reference: Proven):
    model = build_model(edges)
    solve(model)
    check_order(edges, model, reference)
    assert model.objective_estimation > model.objective_value - 1


def check_order(edges: Edges, model: gp.Model, reference: Proven | Published):
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert reference.matches(model.objective_value)
    order = get_order(model)
    assert sorted(order) == sorted(get_neighbors(edges))
    assert get_width(edges, order) == reference.value


def test_size():
    """The files of the DIMACS collection have 20 and 71 edges."""
    assert [len(load(f"myciel{level}")) for level in (3, 4)] == [20, 71]
