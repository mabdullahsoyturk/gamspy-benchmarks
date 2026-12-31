from itertools import permutations

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from qaplib.quadratic_assignment import gamspy_model, linearized
from qaplib.quadratic_assignment.data_loader import Data, load

OPTIMAL = (
    "QAPLIB, values marked OPT, https://coral.ise.lehigh.edu/data-sets/qaplib/"
    "qaplib-problem-instances-and-solutions/"
)


def check(name: str, model: gp.Model, value: int) -> None:
    """Check the cost against the published one, and that the assignment has it."""
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(value, OPTIMAL, integer=True).matches(model.objective_value)

    data = load(name)
    location = gamspy_model.get_assignment(model)
    assert sorted(location) == data.facilities
    assert sorted(location.values()) == data.locations
    distance = data.distances.set_index(["from", "to"])["distance"]
    flows = data.flows.itertuples(index=False, name=None)
    assert sum(f * distance[location[i], location[j]] for i, j, f in flows) == value


def test_parser():
    # The first row of flows is 0, 90, 10, 23, 43, followed by zeros.
    data = load("chr12a")
    assert data.facilities == data.locations == list(range(1, 13))
    first = data.flows.query("`from` == 1")
    assert first["to"].tolist() == [2, 3, 4, 5]
    assert first["flow"].tolist() == [90, 10, 23, 43]
    assert len(data.flows) == 2 * 11
    # The first row of distances is 0, 36, 54, 26, ...
    assert len(data.distances) == 12 * 11
    assert data.distances["distance"].tolist()[:3] == [36, 54, 26]


@pytest.mark.download
def test_parser_when_distances_come_first():
    # Locations 1 to 5 of nug14 are next to each other in the first row of a grid.
    data = load("nug14")
    first = data.distances.query("`from` == 1")
    assert first["distance"].tolist()[:4] == [1, 2, 3, 4]


@pytest.mark.parametrize("formulation", [gamspy_model, linearized])
def test_flows_and_distances_that_differ_by_direction(formulation):
    flows = [(1, 2, 5), (2, 1, 1), (3, 1, 4), (2, 4, 7), (4, 3, 2)]
    distances = [
        *((1, 2, 3), (1, 3, 9), (1, 4, 2), (2, 1, 8), (2, 3, 1), (2, 4, 6)),
        *((3, 1, 4), (3, 2, 7), (3, 4, 5), (4, 1, 6), (4, 2, 2), (4, 3, 8)),
    ]
    data = Data(
        facilities=[1, 2, 3, 4],
        locations=[1, 2, 3, 4],
        flows=pd.DataFrame(flows, columns=["from", "to", "flow"]),
        distances=pd.DataFrame(distances, columns=["from", "to", "distance"]),
    )
    distance = {(start, end): value for start, end, value in distances}
    best = min(
        sum(f * distance[place[i - 1], place[j - 1]] for i, j, f in flows)
        for place in permutations(data.locations)
    )
    model = formulation.build_model(data)
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == pytest.approx(best)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("chr12a", 9552),
        pytest.param("scr12", 31410, marks=pytest.mark.download),
    ],
)
def test_quadratic(name, value):
    model = gamspy_model.build_model(load(name))
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    check(name, model, value)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("chr12a", 9552),
        pytest.param("nug12", 578, marks=pytest.mark.full_license),
        pytest.param("scr12", 31410, marks=pytest.mark.download),
        pytest.param("chr15a", 9896, marks=pytest.mark.download),
    ],
)
def test_linearized(name, value):
    model = linearized.build_model(load(name))
    model.solve(options=gp.Options(relative_optimality_gap=0))
    check(name, model, value)
