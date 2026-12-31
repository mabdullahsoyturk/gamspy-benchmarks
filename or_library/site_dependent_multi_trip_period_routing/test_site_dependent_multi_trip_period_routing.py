import math
import random
from itertools import combinations, pairwise, product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven
from or_library.site_dependent_multi_trip_period_routing.data_loader import (
    Data,
    load,
    parse,
)
from or_library.site_dependent_multi_trip_period_routing.gamspy_model import (
    build_model,
    get_trips,
)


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


def check_trips(data: Data, trips: dict[tuple[int, int], list[list[int]]]) -> float:
    """Check the trips without GAMSPy, and return the total cost."""
    places = data.places.set_index("place")
    vehicles = data.vehicles.set_index("vehicle")
    access = set(data.access.itertuples(index=False, name=None))
    distances = find_distances(data)
    total = 0.0
    visits = {customer: [] for customer in places.index if customer}
    for (vehicle, day), day_trips in trips.items():
        time = 0.0
        for trip in day_trips:
            load = sum(places["demand"][customer] for customer in trip)
            assert load <= vehicles["capacity"][vehicle]
            distance = sum(distances[step] for step in pairwise([0, *trip, 0]))
            total += vehicles["cost"][vehicle] * distance
            time += data.travel_time * distance + data.load_time * load
            for customer in trip:
                assert (customer, vehicle) in access
                visits[customer].append(day)
                time += places["unload_time"][customer] * places["demand"][customer]
        assert time <= vehicles["longest_day"][vehicle] + 1e-6
    plans = find_plans(data)
    for customer, days in visits.items():
        assert len(set(days)) == len(days)
        assert set(days) in plans[customer]
    return total


def split(group: frozenset[int]) -> list[frozenset[int]]:
    """Return all parts of a group, including the empty one and the group itself."""
    return [
        frozenset(part)
        for size in range(len(group) + 1)
        for part in combinations(sorted(group), size)
    ]


def find_lowest_cost(data: Data) -> float:
    """Return the lowest total cost, or infinity, without GAMSPy.

    First find the cheapest trips for each set of customers. Then try all plans.
    """
    distances = find_distances(data)
    places = data.places.set_index("place")
    customers = [place for place in places.index if place]
    groups = split(frozenset(customers))  # small groups come first
    # paths[group, last]: shortest path from the depot through a group to its last place
    paths = {(frozenset([c]), c): distances[0, c] for c in customers}
    one_trip = {}
    for group in groups[1:]:
        for last in group:
            before = group - {last}
            if before:
                paths[group, last] = min(
                    paths[before, c] + distances[c, last] for c in before
                )
        one_trip[group] = min(paths[group, c] + distances[c, 0] for c in group)

    best = {group: 0.0 if not group else math.inf for group in groups}
    for vehicle in data.vehicles.itertuples():
        reach = set(data.access.query("vehicle == @vehicle.vehicle")["place"])
        # The shortest trips also take the least time, because the same customers always
        # need the same time to load and unload.
        shortest = {frozenset(): 0.0}
        for group in groups[1:]:
            shortest[group] = min(
                one_trip[part] + shortest[group - part]
                for part in split(group)[1:]
                if places["demand"][list(part)].sum() <= vehicle.capacity
            )
        costs = {}
        for group, distance in shortest.items():
            rows = places.loc[list(group)]
            time = data.travel_time * distance + float(
                (rows["demand"] * (data.load_time + rows["unload_time"])).sum()
            )
            if group <= reach and time <= vehicle.longest_day:
                costs[group] = vehicle.cost * distance
        best = {
            group: min(
                costs[part] + best[group - part]
                for part in split(group)
                if part in costs
            )
            for group in groups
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
    customers = range(1, 6)
    places = [(0, 0.0, 0.0, 0, 0.0)]
    for c in customers:
        x, y = rng.randint(-20, 20), rng.randint(-20, 20)
        demand, unload_time = rng.randint(1, 4), rng.randint(1, 2)
        places.append((c, float(x), float(y), demand, float(unload_time)))
    # Plans 1 and 2 are single days, and plan 3 is both.
    plans = pd.DataFrame([(1, 1), (2, 2), (3, 1), (3, 2)], columns=["plan", "day"])
    allowed = [
        (c, plan) for c in customers for plan in rng.choice([[1, 2], [1, 2], [3], [1]])
    ]
    access = [(c, v) for c in customers for v in rng.choice([[1, 2], [1], [2]])]
    vehicles = [
        (1, rng.randint(6, 9), float(rng.randint(80, 160)), 1.0),
        (2, rng.randint(8, 12), float(rng.randint(80, 160)), 2.0),
    ]
    return Data(
        days=2,
        travel_time=1.2,
        load_time=2.0,
        vehicles=pd.DataFrame(
            vehicles, columns=["vehicle", "capacity", "longest_day", "cost"]
        ),
        places=pd.DataFrame(
            places, columns=["place", "x", "y", "demand", "unload_time"]
        ),
        plans=plans,
        allowed=pd.DataFrame(allowed, columns=["place", "plan"]),
        access=pd.DataFrame(access, columns=["place", "vehicle"]),
    )


def solve(model: gp.Model) -> float:
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("sdmtpvrp1")
    assert (data.days, data.travel_time, data.load_time) == (2, 1.2, 2)
    assert data.vehicles.values.tolist() == [[1, 100, 1800, 1], [2, 150, 1800, 2]]
    assert data.places.iloc[0].tolist() == [0, 19.085, -15.593, 0, 0]
    assert data.places.iloc[1].tolist() == [1, -22.385, -16.33, 3, 2]
    assert len(data.places) == 51
    assert find_plans(data)[1] == [{1}, {2}]
    vehicles = data.access.groupby("place")["vehicle"].apply(list)
    assert vehicles[1] == [1]
    assert vehicles[13] == [2]
    # The last customer has two visits, and both types of vehicles can reach it.
    assert find_plans(data)[50] == [{1, 2}]
    assert vehicles[50] == [1, 2]


SMALL_FILE = [
    "1 1 1 2 3 1.2",
    "0 0 2",
    "2 10 99 1",
    "1 20 99 2",
    "2 30 99 3",
    "5 5 4 2 1 1 1 1 2",
    "1 1",
]


def test_vehicle_types():
    # The file lists types of vehicles for the customer, and not the vehicles.
    data = parse([row.split() for row in SMALL_FILE])
    assert data.access.to_numpy().tolist() == [[1, 1], [1, 3]]


@pytest.mark.parametrize(
    ("row", "text", "message"),
    [
        (0, "1 1 2 2 3 1.2", "isn't complete"),
        (5, "5 5 4 2 1 1 1 2 2", "number of vehicle types for 1 is wrong"),
        (5, "5 5 0 2 1 1 1 1 2", "a positive demand"),
    ],
)
def test_wrong_file(row, text, message):
    rows = [*SMALL_FILE[:row], text, *SMALL_FILE[row + 1 :]]
    with pytest.raises(ValueError, match=message):
        parse([row.split() for row in rows])


def test_example():
    data = load("example")
    model = build_model(data)
    reference = Proven(331.5008, "our own solve")
    assert reference.matches(solve(model))
    trips = get_trips(model)
    assert reference.matches(check_trips(data, trips))
    assert reference.matches(find_lowest_cost(data))
    # A vehicle has to make two trips on one day.
    assert max(len(day_trips) for day_trips in trips.values()) == 2


@pytest.mark.parametrize("seed", [1000, 1032, 2006, 3035])
def test_random_problems(seed):
    # In the last two problems, a vehicle makes two trips on one day. In the first one,
    # it would be wrong to fix a plan, because the days aren't the same.
    data = make_random(seed)
    model = build_model(data)
    lowest = find_lowest_cost(data)
    assert solve(model) == pytest.approx(lowest)
    assert check_trips(data, get_trips(model)) == pytest.approx(lowest)
