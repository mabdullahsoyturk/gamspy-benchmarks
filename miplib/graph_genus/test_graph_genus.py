from collections import defaultdict
from itertools import permutations, product

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.graph_genus.data_loader import Edges, load, simplify
from miplib.graph_genus.gamspy_model import build_model, solve

# For each vertex, the neighbor that comes after another one.
Order = dict[str, dict[str, str]]


def get_neighbors(edges: Edges) -> dict[str, list[str]]:
    neighbors = defaultdict(list)
    for one, two in edges:
        neighbors[one].append(two)
        neighbors[two].append(one)
    return neighbors


def get_genus(edges: Edges, order: Order) -> int:
    """Walk along all faces, and use the formula of Euler."""
    left = {(one, two) for one, near in order.items() for two in near}
    faces = 0
    while left:
        faces += 1
        one, two = min(left)
        while (one, two) in left:
            left.remove((one, two))
            one, two = two, order[two][one]
    genus, rest = divmod(2 - len(order) + len(edges) - faces, 2)
    assert rest == 0
    return genus


def compute_genus(edges: Edges) -> int:
    """Try all orders of the neighbors around each vertex."""
    choices = [
        [
            (vertex, dict(zip((first, *rest), (*rest, first), strict=True)))
            for rest in permutations(others)
        ]
        for vertex, (first, *others) in get_neighbors(edges).items()
    ]
    return min(get_genus(edges, dict(order)) for order in product(*choices))


@pytest.mark.parametrize(
    ("name", "genus"),
    [
        ("k4", 0),
        ("k5", 1),
        ("k3-3", 1),
        ("petersen", 1),
        ("k4-4", 1),
    ],
)
def test_graph_genus(name: str, genus: int):
    edges = load(name)
    if name != "k4-4":
        # The Petersen graph has 1,024 different orders, and k5 has 7,776.
        assert compute_genus(edges) == genus
    model = build_model(edges)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    reference = Published(genus, "formulas for k_n and k_m,n", integer=True)
    if name == "petersen":
        reference = Proven(genus, "all orders", integer=True)
    assert reference.matches(model.objective_value)

    order = defaultdict(dict)
    for (one, vertex, two), value in model.container["follows"].toDict().items():
        if value > 0.5:
            order[vertex][one] = two
    neighbors = get_neighbors(edges)
    assert {v: sorted(near) for v, near in order.items()} == {
        v: sorted(near) for v, near in neighbors.items()
    }
    for vertex, after in order.items():
        # All neighbors are in one circle.
        reached, other = {neighbors[vertex][0]}, after[neighbors[vertex][0]]
        while other not in reached:
            reached.add(other)
            other = after[other]
        assert reached == set(after)
    assert get_genus(edges, order) == genus


def test_simplify():
    """Lines with more points and dead ends don't change a graph."""
    # Each vertex of this graph has three edges, the smallest number that must stay.
    edges = load("k3-3")
    [one, two], *others = edges
    longer = [(one, "x"), ("x", "y"), ("y", two), *others, ("y", "z")]
    assert simplify(longer) == sorted(edges)
    assert simplify([*longer, (one, two)]) == sorted(edges)
    assert simplify([(one, "x"), ("x", two)]) == []
    assert load("k2") == load("k1-3") == load("k2-3") == []


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "vertices", "edges"), [("g.31.8", 31, 58), ("grafo5708.48", 30, 57)]
)
def test_files(name: str, vertices: int, edges: int):
    graph = load(name)
    assert (len(get_neighbors(graph)), len(graph)) == (vertices, edges)
