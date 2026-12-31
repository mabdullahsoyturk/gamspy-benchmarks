from itertools import pairwise, permutations

import numpy as np
import pandas as pd
import pytest

from common.reference import Proven, Published
from tsplib.asymmetric_tsp.data_loader import Data, load
from tsplib.asymmetric_tsp.gamspy_model import build_model, solve, split_into_trips

OPTIMAL = (
    "TSPLIB, best known solutions for asymmetric TSPs, https://web.archive.org/web/"
    "20230519120135/http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/ATSP.html"
)


def get_length(data: Data, trip: list[str]) -> int:
    """Check that the trip visits every city once, and return its length."""
    assert sorted(map(int, trip)) == data.cities
    distance = data.distances.set_index(["from", "to"])["distance"]
    return sum(distance[int(a), int(b)] for a, b in pairwise([*trip, trip[0]]))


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


def make_random(seed: int, n: int = 7) -> Data:
    """Return a problem with two groups of cities that are far from each other."""
    random = np.random.default_rng(seed)
    group = np.arange(n) % 2
    matrix = random.integers(1, 30, (n, n)) + 50 * (group[:, None] != group)
    records = [
        (i + 1, j + 1, matrix[i, j]) for i in range(n) for j in range(n) if i != j
    ]
    distances = pd.DataFrame(records, columns=["from", "to", "distance"])
    return Data(list(range(1, n + 1)), distances)


def test_example():
    data = load("example")
    distance = data.distances.set_index(["from", "to"])["distance"]
    assert [distance[1, 2], distance[1, 3], distance[2, 1]] == [72, 28, 89]
    model = build_model(data)
    trip = solve(model)
    assert Proven(371, "our own solve", integer=True).matches(model.objective_value)
    assert get_length(data, trip) == 371
    assert find_shortest(data) == 371


@pytest.mark.download
def test_parser():
    # The first row of the file starts with 100000000, 26, 82.
    data = load("ftv33")
    assert data.cities == list(range(1, 35))
    assert len(data.distances) == 34 * 33
    distance = data.distances.set_index(["from", "to"])["distance"]
    assert [distance[1, 2], distance[1, 3], distance[2, 1]] == [26, 82, 66]


@pytest.mark.parametrize("seed", range(3))
def test_random_problems(seed):
    data = make_random(seed)
    first, *others = map(str, data.cities)
    trips = ([first, *order] for order in permutations(others))
    shortest = min(get_length(data, trip) for trip in trips)
    model = build_model(data)
    assert get_length(data, solve(model)) == shortest
    assert model.objective_value == pytest.approx(shortest)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        pytest.param("ftv33", 1286, marks=pytest.mark.download),
        pytest.param("br17", 39, marks=pytest.mark.download),
        pytest.param("ftv38", 1530, marks=pytest.mark.download),
        pytest.param(
            "kro124p", 36230, marks=[pytest.mark.download, pytest.mark.full_license]
        ),
        pytest.param(
            "ftv170", 2755, marks=[pytest.mark.download, pytest.mark.full_license]
        ),
    ],
)
def test_published(name, value):
    data = load(name)
    model = build_model(data)
    trip = solve(model)
    assert Published(value, OPTIMAL, integer=True).matches(model.objective_value)
    assert get_length(data, trip) == value


def test_split_into_trips():
    following = {"1": "3", "2": "4", "3": "5", "4": "2", "5": "1"}
    assert split_into_trips(following) == [["1", "3", "5"], ["2", "4"]]
