import math
import random
from itertools import combinations, pairwise, product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from or_library.period_vehicle_routing.data_loader import (
    Data,
    find_fixed_plan,
    load,
    parse,
)
from or_library.period_vehicle_routing.gamspy_model import build_model, get_routes

# The plans in the shortest routes for p14 that we found, for customers 1 to 20
BEST_PLANS = [15, 15, 15, 15, 10, 5, 10, 5, 10, 5, 10, 5, 1, 8, 1, 8, 4, 8, 1, 8]


def find_distances(data: Data) -> dict[tuple[int, int], float]:
    places = list(data.places.itertuples())
    return {
        (a.place, b.place): math.hypot(a.x - b.x, a.y - b.y)
        for a in places
        for b in places
    }


def find_plans(data: Data) -> dict[int, list[set[int]]]:
    """Return the sets of days that each customer can have."""
    days = data.plans.groupby("plan")["day"].apply(set)
    return {
        place: [days[plan] for plan in plans]
        for place, plans in data.allowed.groupby("place")["plan"]
    }


def check_routes(data: Data, routes: dict[int, list[list[int]]]) -> float:
    """Check the routes without GAMSPy, and return the total distance."""
    demand = data.places.set_index("place")["demand"]
    distances = find_distances(data)
    total = 0.0
    visits = {customer: [] for customer in demand.index if customer}
    for day, day_routes in routes.items():
        assert len(day_routes) <= data.vehicles
        for route in day_routes:
            assert sum(demand[customer] for customer in route) <= data.capacity
            total += sum(distances[step] for step in pairwise([0, *route, 0]))
            for customer in route:
                visits[customer].append(day)
    plans = find_plans(data)
    for customer, days in visits.items():
        assert len(set(days)) == len(days)
        assert set(days) in plans[customer]
    return total


def find_shortest(data: Data) -> float:
    """Return the shortest total distance, or infinity, without GAMSPy.

    First find the shortest routes for each set of customers. Then try all plans.
    """
    distances = find_distances(data)
    demand = data.places.set_index("place")["demand"].to_dict()
    customers = [place for place in demand if place]
    sets = [
        frozenset(group)
        for size in range(len(customers) + 1)
        for group in combinations(customers, size)
    ]
    # paths[group, last]: shortest path from the depot through a group to its last place
    paths = {(frozenset([c]), c): distances[0, c] for c in customers}
    one_route = {frozenset(): 0.0}
    for group in sets[1:]:
        for last in group:
            before = group - {last}
            if before:
                paths[group, last] = min(
                    paths[before, c] + distances[c, last] for c in before
                )
        fits = sum(demand[c] for c in group) <= data.capacity
        one_route[group] = (
            min(paths[group, c] + distances[c, 0] for c in group) if fits else math.inf
        )
    best = one_route
    for _ in range(data.vehicles - 1):
        best = {
            group: min(
                best[group - frozenset(part)] + one_route[frozenset(part)]
                for size in range(len(group) + 1)
                for part in combinations(group, size)
            )
            for group in sets
        }
    plans = find_plans(data)
    return min(
        sum(
            best[frozenset(c for c in customers if day in chosen[c - 1])]
            for day in range(1, data.days + 1)
        )
        for chosen in product(*(plans[c] for c in customers))
    )


def make_random(seed: int) -> Data:
    rng = random.Random(seed)
    customers = range(1, 7)
    places = [(0, 0, 0, 0)] + [
        (c, rng.randint(-20, 20), rng.randint(-20, 20), rng.randint(1, 6))
        for c in customers
    ]
    codes = {1: [1, 2, 4], 2: [3, 5, 6], 3: [7]}  # by the number of visits in 3 days
    days = {1: [3], 2: [2], 4: [1], 3: [2, 3], 5: [1, 3], 6: [1, 2], 7: [1, 2, 3]}
    return Data(
        vehicles=2,
        capacity=9,
        days=3,
        places=pd.DataFrame(places, columns=["place", "x", "y", "demand"]),
        plans=pd.DataFrame(
            [(code, day) for code in days for day in days[code]],
            columns=["plan", "day"],
        ),
        allowed=pd.DataFrame(
            [(c, code) for c in customers for code in codes[rng.randint(1, 3)]],
            columns=["place", "plan"],
        ),
    )


def solve(model: gp.Model) -> float:
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


@pytest.mark.download
def test_parser():
    data = load("p14")
    assert (data.vehicles, data.capacity, data.days) == (2, 20, 4)
    assert data.places.iloc[0].tolist() == [0, 0, 0, 0]
    assert data.places.iloc[-1].tolist() == [20, 28.978, -7.765, 1]
    plans = find_plans(data)
    assert plans[1] == [{1, 2, 3, 4}]
    assert plans[5] == [{2, 4}, {1, 3}]
    assert plans[20] == [{4}, {3}, {2}, {1}]


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("0 20 0 20", "0 10 0 20", "equal capacities, and no time limits"),
        ("0 20 0 20", "5 20 0 20", "equal capacities, and no time limits"),
        ("0 20 0 20", "5 20 5 20", "equal capacities, and no time limits"),
        ("1 1 1 2", "2 1 1 2", "isn't a complete period vehicle routing problem"),
        ("1 1 1 2", "1 1 2 2", "isn't a complete period vehicle routing problem"),
        ("5 1 2 1 2", "5 1 3 1 2", "number of plans for place 1 is wrong"),
        ("5 1 2 1 2", "0 1 2 1 2", "a positive demand"),
    ],
)
def test_wrong_file(old, new, message):
    # One customer needs 5 units on one of two days.
    text = "1 1 1 2 0 20 0 20 0 0 0 0 0 0 0 1 3 4 0 5 1 2 1 2"

    def split(text: str) -> list[list[str]]:
        words = text.split()
        ends = [0, 4, 6, 8, 15, len(words)]
        return [words[start:end] for start, end in pairwise(ends)]

    assert parse(split(text)).vehicles == 1
    with pytest.raises(ValueError, match=message):
        parse(split(text.replace(old, new, 1)))


@pytest.mark.download
def test_fixed_plan_of_p14():
    data = load("p14")
    assert find_fixed_plan(data.days, data.plans, data.allowed) == (13, 1)


def test_fixed_plan():
    data = load("example")
    assert find_fixed_plan(data.days, data.plans, data.allowed) == (5, 1)
    # If customer 2 has to be visited on days 2 and 4, the days can only be shifted by
    # two. That can't turn day 4 into day 1, for example.
    row = data.allowed.query("place == 2 and plan == 10").index
    allowed = data.allowed.drop(row)
    assert find_fixed_plan(data.days, data.plans, allowed) is None


def test_example():
    data = load("example")
    model = build_model(data)
    reference = Proven(453.4209, "our own solve")
    assert reference.matches(solve(model))
    assert reference.matches(check_routes(data, get_routes(model)))
    assert reference.matches(find_shortest(data))


@pytest.mark.parametrize("seed", [0, 8, 16, 27])
def test_random_problems(seed):
    # In these problems, more vehicles or a larger capacity would give shorter routes.
    data = make_random(seed)
    model = build_model(data)
    shortest = find_shortest(data)
    assert solve(model) == pytest.approx(shortest)
    assert check_routes(data, get_routes(model)) == pytest.approx(shortest)


@pytest.mark.download
def test_p14():
    # It takes minutes to prove that these plans are the best ones. If they are fixed,
    # the model only has to find the routes.
    reference = Published(954.81, "Bartolini (2009), Table 3.2")
    data = load("p14")
    model = build_model(data)
    choose = model.container["choose"]
    for customer, plan in enumerate(BEST_PLANS, start=1):
        choose.fx[str(customer), str(plan)] = 1
    assert reference.matches(solve(model))
    assert reference.matches(check_routes(data, get_routes(model)))
