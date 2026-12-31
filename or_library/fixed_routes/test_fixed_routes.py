import math
import random
from itertools import combinations, pairwise, permutations

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven
from or_library.fixed_routes.data_loader import (
    Data,
    load,
    parse_coordinates,
    parse_demand,
    parse_table,
)
from or_library.fixed_routes.gamspy_model import build_model, get_routes


def find_distances(data: Data) -> dict[tuple[int, int], float]:
    """Return the distances in both directions."""
    distances = {}
    for start, end, distance in data.distance.itertuples(index=False):
        distances[start, end] = distances[end, start] = distance
    return distances


def fits(data: Data, route: list[int]) -> bool:
    """Check if a vehicle can carry the demand on each day."""
    on_route = data.demand[data.demand["place"].isin(route)]
    return on_route.groupby("day")["demand"].sum().max() <= data.capacity


def check_routes(data: Data, routes: list[list[int]]) -> float:
    """Check the routes without GAMSPy, and return the distance on each day."""
    distances = find_distances(data)
    assert all(fits(data, route) for route in routes)
    visited = sorted(customer for route in routes for customer in route)
    assert visited == sorted(data.demand["place"].unique())
    return sum(distances[s] for route in routes for s in pairwise([0, *route, 0]))


def find_shortest(data: Data) -> float:
    """Return the shortest distance without GAMSPy."""
    distances = find_distances(data)
    customers = sorted(data.demand["place"].unique())
    best = {frozenset(): 0.0}
    one_route = {}
    for size in range(1, len(customers) + 1):
        for group in map(frozenset, combinations(customers, size)):
            if fits(data, list(group)):
                one_route[group] = min(
                    sum(distances[step] for step in pairwise([0, *order, 0]))
                    for order in permutations(group)
                )
            # The route that visits the first customer, and the best routes for the rest
            best[group] = min(
                distance + best[group - route]
                for route, distance in one_route.items()
                if route <= group and min(group) in route
            )
    return best[frozenset(customers)]


def make_random(seed: int) -> Data:
    rng = random.Random(seed)
    points = [(rng.randint(-20, 20), rng.randint(-20, 20)) for _ in range(8)]
    days = range(1, rng.randint(2, 4) + 1)
    return Data(
        capacity=20,
        demand=pd.DataFrame(
            [(i, day, rng.randint(1, 13)) for i in range(1, 8) for day in days],
            columns=["place", "day", "demand"],
        ),
        distance=pd.DataFrame(
            [
                (i, j, math.dist(points[i], points[j]))
                for i, j in combinations(range(8), 2)
            ],
            columns=["start", "end", "distance"],
        ),
    )


def solve(model: gp.Model) -> float:
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_table():
    data = load("fixed1")
    assert data.capacity == 300
    assert len(data.demand) == 6 * 5
    assert data.demand.iloc[0].tolist() == [1, 1, 101]
    assert data.demand.iloc[-1].tolist() == [6, 5, 94]
    distances = find_distances(data)
    assert len(distances) == 7 * 6
    assert distances[0, 1] == 10
    assert distances[4, 5] == 10
    assert distances[5, 6] == 12


def test_coordinates():
    text = "2 160 999999 0\n 30 40\n 37 52 7\n 49 49 30\n"
    capacity, distance = parse_coordinates(text)
    assert capacity == 160
    assert distance[["start", "end"]].to_numpy().tolist() == [[0, 1], [0, 2], [1, 2]]
    assert distance["distance"].iloc[0] == pytest.approx(math.hypot(7, 12))


def test_wrapped_table():
    # Long rows of a table continue on the next line.
    assert parse_table("1 5 10 2 6 20\n12").to_numpy().tolist() == [
        [0, 1, 10],
        [0, 2, 20],
        [1, 2, 12],
    ]


@pytest.mark.parametrize("text", ["1 2 5", "1 2 5 0"])
def test_wrong_demand(text):
    with pytest.raises(ValueError, match="a positive demand on each day"):
        parse_demand(text)


@pytest.mark.parametrize("seed", [3003, 3005, 3009])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    shortest = find_shortest(data)
    assert solve(model) == pytest.approx(shortest)
    assert check_routes(data, get_routes(model)) == pytest.approx(shortest)


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("fixed1", Proven(132, "our own solve", integer=True)),
        ("fixed2", Proven(290, "our own solve", integer=True)),
    ],
)
def test_proven(name, reference):
    data = load(name)
    model = build_model(data)
    assert reference.matches(solve(model))
    assert reference.matches(check_routes(data, get_routes(model)))


def test_fixed1():
    # find_shortest tries all routes, and needs no solver.
    assert find_shortest(load("fixed1")) == 132


def test_unknown_problem():
    with pytest.raises(ValueError, match="fixed3"):
        load("fixed3")
