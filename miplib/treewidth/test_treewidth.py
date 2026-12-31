from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.treewidth.data_loader import Edges, load
from miplib.treewidth.gamspy_model import build_model, get_order, solve

RING = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (1, 6)]
TREE = [(1, 2), (1, 3), (1, 4), (2, 5), (2, 6), (3, 7), (3, 8), (4, 9), (4, 10)]
GRID = [
    edge
    for vertex in range(1, 10)
    for edge in ((vertex, vertex + 1), (vertex, vertex + 3))
    if edge[1] <= 9 and not (edge[1] == vertex + 1 and vertex % 3 == 0)
]
# In this graph, it matters that the model adds edges in both directions.
MIXED = [
    *[(1, 2), (1, 4), (1, 5), (1, 6), (2, 4), (2, 6)],
    *[(3, 4), (3, 5), (3, 7), (4, 5), (4, 7)],
]


def get_neighbors(edges: Edges) -> dict[int, set[int]]:
    neighbors = {vertex: set() for edge in edges for vertex in edge}
    for one, two in edges:
        neighbors[one].add(two)
        neighbors[two].add(one)
    return neighbors


def get_width(edges: Edges, order: list[int]) -> int:
    """Remove the vertices one by one, and count the neighbors."""
    neighbors, width = get_neighbors(edges), 0
    for vertex in order:
        near = neighbors.pop(vertex)
        width = max(width, len(near))
        for other in near:
            neighbors[other] |= near
            neighbors[other] -= {other, vertex}
    return width


def compute_treewidth(edges: Edges) -> int:
    """Compute the best width for each set of vertices that is removed first."""
    neighbors = get_neighbors(edges)

    def count(removed: frozenset[int], vertex: int) -> int:
        """Count the neighbors of the vertex after the others are removed."""
        reached, todo = {vertex}, [vertex]
        while todo:
            new = neighbors[todo.pop()] - reached
            reached |= new
            todo += new & removed
        return len(reached - removed) - 1

    best = {frozenset(): 0}
    for size in range(1, len(neighbors) + 1):
        for removed in map(frozenset, combinations(neighbors, size)):
            best[removed] = min(
                max(best[removed - {last}], count(removed - {last}, last))
                for last in removed
            )
    return best[frozenset(neighbors)]


@pytest.mark.parametrize(
    ("edges", "width"),
    [(TREE, 1), (RING, 2), (GRID, 3), (MIXED, 2), (load("myciel3"), 5)],
)
def test_treewidth(edges: Edges, width: int):
    assert compute_treewidth(edges) == width
    model = build_model(edges)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert Proven(width, "all sets of vertices", integer=True).matches(
        model.objective_value
    )
    order = get_order(model)
    assert sorted(order) == sorted(get_neighbors(edges))
    assert get_width(edges, order) == width


@pytest.mark.full_license
def test_myciel4():
    """This graph is hard, so only check the solution that is found in a short time."""
    edges = load("myciel4")
    model = build_model(edges)
    solve(model, time_limit=15)
    assert model.status == gp.ModelStatus.Integer
    assert get_width(edges, get_order(model)) <= round(model.objective_value)
    # No solution is better than the published one, and no lower bound is above it.
    published = Published(10, "MIPLIB 2017, tw-myciel4", integer=True)
    assert model.objective_estimation <= published.value <= model.objective_value + 1e-6


def test_size():
    """The files of the DIMACS collection have 20 and 71 edges."""
    assert [len(load(f"myciel{level}")) for level in (3, 4)] == [20, 71]
