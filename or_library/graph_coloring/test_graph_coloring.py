from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Proven
from or_library.graph_coloring.data_loader import (
    Graph,
    find_groups,
    load,
    read_graph,
)
from or_library.graph_coloring.gamspy_model import build_model, get_coloring

OWN_SOLVE = "solved to optimality with CPLEX"


def solve(data):
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def test_parser():
    graph = read_graph("gcol3")
    assert len(graph.nodes) == 100
    assert len(set(graph.edges)) == 2482


def test_groups():
    # A path of four nodes: these are the only groups that can't be extended.
    data = find_groups(Graph(nodes=[1, 2, 3, 4], edges=[(1, 2), (2, 3), (3, 4)]))
    groups = data.members.groupby("group")["node"].apply(tuple)
    assert sorted(groups) == [(1, 3), (1, 4), (2, 4)]


@pytest.mark.parametrize(
    ("nodes", "edges", "colors"),
    [
        (5, [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1)], 3),  # odd cycle
        (4, list(combinations(range(1, 5), 2)), 4),  # every pair is connected
        (3, [], 1),  # no edges
    ],
)
def test_small_graphs(nodes, edges, colors):
    data = find_groups(Graph(nodes=list(range(1, nodes + 1)), edges=edges))
    assert solve(data).objective_value == colors


@pytest.mark.full_license
@pytest.mark.parametrize(
    "name",
    ["gcol3", pytest.param("gcol2", marks=pytest.mark.download)],
)
def test_graph_coloring(name):
    data = load(name)
    model = solve(data)
    reference = Proven(15, OWN_SOLVE, integer=True)
    assert reference.matches(model.objective_value)

    coloring = get_coloring(model, data)
    assert sorted(coloring) == data.nodes
    assert len(set(coloring.values())) == reference.value
    assert all(coloring[a] != coloring[b] for a, b in read_graph(name).edges)
