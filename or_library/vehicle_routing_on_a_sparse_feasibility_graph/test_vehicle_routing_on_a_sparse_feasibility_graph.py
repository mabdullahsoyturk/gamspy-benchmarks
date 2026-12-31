import math
import random
from itertools import combinations, pairwise

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven
from or_library.vehicle_routing_on_a_sparse_feasibility_graph.data_loader import (
    Data,
    load,
    parse,
)
from or_library.vehicle_routing_on_a_sparse_feasibility_graph.gamspy_model import (
    build_model,
    get_routes,
)


def find_distances(data: Data) -> dict[tuple[int, int], float]:
    """Return the length of each road, in both directions."""
    points = [(row.x, row.y) for row in data.places.itertuples()]
    lengths = {}
    for start, end in data.roads.itertuples(index=False):
        length = math.dist(points[start], points[end])
        lengths[start, end] = lengths[end, start] = length
    return lengths


def check_routes(data: Data, routes: list[list[int]]) -> float:
    """Check the routes without GAMSPy, and return the total distance."""
    distances = find_distances(data)
    allowance = data.places["allowance"]
    total = 0.0
    for route in routes:
        # A pair of places without a road is not in the dictionary, and gives an error.
        distance = sum(distances[step] for step in pairwise([0, *route, 0]))
        assert distance + sum(allowance[c] for c in route) <= data.longest + 1e-6
        total += distance
    visited = sorted(customer for route in routes for customer in route)
    assert visited == list(range(1, len(data.places)))
    return total


def find_shortest(data: Data) -> float:
    """Return the shortest total distance, or infinity, without GAMSPy."""
    distances = find_distances(data)
    allowance = data.places["allowance"]
    customers = range(1, len(data.places))
    groups = [
        frozenset(group)
        for size in range(1, len(customers) + 1)
        for group in combinations(customers, size)
    ]
    # paths[group, last]: shortest path from the depot through a group to its last place
    paths = {}
    best = {frozenset(): 0.0}
    one_route = {}
    for group in groups:
        for last in group:
            before = group - {last}
            starts = [(paths[before, c], c) for c in before] if before else [(0.0, 0)]
            paths[group, last] = min(
                length + distances.get((place, last), math.inf)
                for length, place in starts
            )
        distance = min(paths[group, c] + distances.get((c, 0), math.inf) for c in group)
        fits = distance + sum(allowance[c] for c in group) <= data.longest
        one_route[group] = distance if fits else math.inf
        # The route that visits the first customer, and the best routes for the others
        first = min(group)
        best[group] = min(
            one_route[part] + best[group - part]
            for size in range(1, len(group) + 1)
            for part in map(frozenset, combinations(group, size))
            if first in part
        )
    return best[frozenset(customers)]


def make_random(seed: int) -> Data:
    rng = random.Random(seed)
    places = [(0, 0.0, 0.0, 0.0)] + [
        (c, float(rng.randint(-20, 20)), float(rng.randint(-20, 20)), rng.uniform(1, 9))
        for c in range(1, 8)
    ]
    roads = [
        (start, end)
        for start, end in combinations(range(8), 2)
        if rng.random() < (0.8 if start == 0 else 0.5)
    ]
    return Data(
        longest=float(rng.randint(70, 110)),
        places=pd.DataFrame(places, columns=["place", "x", "y", "allowance"]),
        roads=pd.DataFrame(roads, columns=["start", "end"]),
    )


def solve(model: gp.Model) -> float:
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("vrpfeas1")
    assert data.longest == 200
    assert len(data.places) == 51
    assert data.places.iloc[0].tolist() == [0, 30, 40, 0]
    assert data.places.iloc[1].tolist() == [1, 37, 52, 10]
    assert len(data.roads) == 187
    assert [34, 50] in data.roads.to_numpy().tolist()


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        (["2 9 99", "0 0", "3 4 6 1", "1 1 5 1"], "carry all goods at once"),
        (["1 9 99", "0 0", "3 4 6 0", "0 1", "1 0"], "a positive allowance"),
        (["1 9 99", "0 0", "3 4 6 1", "0 1"], "twice"),
    ],
)
def test_wrong_file(rows, message):
    with pytest.raises(ValueError, match=message):
        parse([row.split() for row in rows])


@pytest.mark.parametrize("seed", [5010, 5018, 5023])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    shortest = find_shortest(data)
    assert solve(model) == pytest.approx(shortest)
    assert check_routes(data, get_routes(model)) == pytest.approx(shortest)


def test_vrpfeas1():
    data = load("vrpfeas1")
    model = build_model(data)
    reference = Proven(555.4302, "our own solve")
    assert reference.matches(solve(model))
    assert reference.matches(check_routes(data, get_routes(model)))
