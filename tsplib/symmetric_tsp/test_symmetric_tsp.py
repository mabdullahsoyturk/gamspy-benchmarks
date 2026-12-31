import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from tsplib.symmetric_tsp import gamspy_model, subtour_elimination
from tsplib.symmetric_tsp.data_loader import Data, load

OPTIMAL = (
    "TSPLIB, optimal solutions for symmetric TSPs, https://web.archive.org/web/"
    "20230519120155/http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/STSP.html"
)


def find_shortest(data: Data) -> float:
    """Return the length of the shortest trip, without the model.

    shortest[group, last] is the length of the shortest path from the first city through
    a group of other cities to the last one of them.
    """
    n = len(data.cities) - 1
    distance = np.zeros((n + 1, n + 1))
    start, end, length = data.distances.to_numpy().T
    distance[start - 1, end - 1] = length
    shortest = np.full((2**n, n), np.inf)
    for group in range(1, 2**n):
        for last in range(n):
            before = group ^ 1 << last
            if before == 0:
                shortest[group, last] = distance[0, last + 1]
            elif before < group:
                paths = shortest[before] + distance[1:, last + 1]
                shortest[group, last] = paths.min()
    return (shortest[-1] + distance[1:, 0]).min()


def check(name: str, length: float, trip: list[str], value: int) -> None:
    """Check the length against the reference value, and that the trip has it."""
    if name == "example":
        reference = Proven(value, "our own solve", integer=True)
    else:
        reference = Published(value, OPTIMAL, integer=True)
    assert reference.matches(length)

    data = load(name)
    assert sorted(map(int, trip)) == data.cities
    distance = data.distances.set_index(["from", "to"])["distance"]
    legs = zip(trip, trip[1:] + trip[:1], strict=True)
    assert sum(distance[int(a), int(b)] for a, b in legs) == value


def test_example():
    assert find_shortest(load("example")) == 286


@pytest.mark.download
def test_parser():
    # The file lists 0, 257, 0, 187, 196, 0: the lower triangle, row by row.
    data = load("gr24")
    assert data.cities == list(range(1, 25))
    assert len(data.distances) == 24 * 23
    distance = data.distances.set_index(["from", "to"])["distance"]
    assert (distance[2, 1], distance[3, 1], distance[3, 2]) == (257, 187, 196)
    assert (distance[1, 2], distance[1, 3], distance[2, 3]) == (257, 187, 196)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("example", 286),
        pytest.param("gr24", 1272, marks=pytest.mark.download),
        pytest.param("burma14", 3323, marks=pytest.mark.download),
    ],
)
def test_mtz(name, value):
    model = gamspy_model.build_model(load(name))
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    check(name, model.objective_value, gamspy_model.get_trip(model), value)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("example", 286),
        pytest.param("dantzig42", 699, marks=pytest.mark.download),
        pytest.param("att48", 10628, marks=pytest.mark.download),
        pytest.param("gr120", 6942, marks=pytest.mark.download),
        pytest.param("a280", 2579, marks=pytest.mark.download),
    ],
)
def test_subtour_elimination(name, value):
    model = subtour_elimination.build_model(load(name))
    trip = subtour_elimination.solve(model)
    check(name, model.objective_value, trip, value)


def test_split_into_trips():
    edges = [("1", "2"), ("4", "5"), ("2", "3"), ("5", "6"), ("1", "3"), ("4", "6")]
    trips = subtour_elimination.split_into_trips(edges)
    assert sorted(sorted(trip) for trip in trips) == [["1", "2", "3"], ["4", "5", "6"]]
