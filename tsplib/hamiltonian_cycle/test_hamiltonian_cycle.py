from itertools import pairwise

import pandas as pd
import pytest

from tsplib.hamiltonian_cycle.data_loader import Data, load
from tsplib.hamiltonian_cycle.gamspy_model import build_model, solve, split_into_trips


def make_graph(edges: list[tuple[int, int]]) -> Data:
    table = pd.DataFrame([sorted(edge) for edge in edges], columns=["from", "to"])
    return Data(sorted({node for edge in edges for node in edge}), table)


def make_star(size: int, step: int) -> Data:
    """Return an outer ring, an inner ring that skips nodes, and spokes between them."""
    ring = [(i, i % size + 1) for i in range(1, size + 1)]
    star = [(size + i, size + (i + step - 1) % size + 1) for i in range(1, size + 1)]
    spokes = [(i, size + i) for i in range(1, size + 1)]
    return make_graph(ring + star + spokes)


def check(data: Data, trip: list[str]) -> None:
    """Check that the trip visits every node once and only uses edges of the graph."""
    trip = [int(node) for node in trip]
    assert sorted(trip) == data.nodes
    edges = set(data.edges.itertuples(index=False, name=None))
    for a, b in pairwise([*trip, trip[0]]):
        assert (min(a, b), max(a, b)) in edges


def test_example_parser():
    data = load("example")
    assert data.nodes == list(range(1, 201))
    assert len(data.edges) == 320
    # The first two lines have the edges 126-123 and 61-152.
    assert data.edges.head(2).to_numpy().tolist() == [[123, 126], [61, 152]]
    assert (data.edges["from"] < data.edges["to"]).all()


@pytest.mark.download
def test_parser():
    data = load("alb1000")
    assert data.nodes == list(range(1, 1001))
    assert len(data.edges) == 1998
    # The first two lines have the edges 1000-593 and 1000-456.
    assert data.edges.head(2).to_numpy().tolist() == [[593, 1000], [456, 1000]]
    assert (data.edges["from"] < data.edges["to"]).all()


# Without the rule against subtours, the solution can be the outer and the inner ring.
# If the rule is too strict, sizes 4 and 6 have no solution.
@pytest.mark.parametrize("size", [4, 5, 6, 7])
def test_small_graphs(size):
    data = make_star(size, 1)
    check(data, solve(build_model(data)))


# The Petersen graph is the most famous graph with three edges at every node, but
# without a Hamiltonian cycle.
def test_graph_without_cycle():
    assert solve(build_model(make_star(5, 2))) is None


# We put a Hamiltonian cycle into the example. TSPLIB has a file with one for each of
# its graphs.
@pytest.mark.parametrize(
    "name",
    [
        "example",
        pytest.param("alb1000", marks=pytest.mark.download),
        pytest.param(
            "alb3000b", marks=[pytest.mark.download, pytest.mark.full_license]
        ),
        pytest.param(
            "alb3000d", marks=[pytest.mark.download, pytest.mark.full_license]
        ),
    ],
)
def test_instances(name):
    data = load(name)
    check(data, solve(build_model(data)))


def test_split_into_trips():
    edges = [("1", "2"), ("4", "5"), ("2", "3"), ("5", "6"), ("1", "3"), ("4", "6")]
    trips = split_into_trips(edges)
    assert sorted(sorted(trip) for trip in trips) == [["1", "2", "3"], ["4", "5", "6"]]
