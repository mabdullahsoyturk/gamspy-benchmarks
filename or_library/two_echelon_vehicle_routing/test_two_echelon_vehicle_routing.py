import math
import random
from dataclasses import replace
from itertools import (
    chain,
    combinations,
    combinations_with_replacement,
    pairwise,
    permutations,
    product,
)

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from or_library.two_echelon_vehicle_routing.data_loader import Data, load, parse
from or_library.two_echelon_vehicle_routing.gamspy_model import (
    build_model,
    get_deliveries,
    get_routes,
)


def find_distances(data: Data) -> dict[tuple[int, int], float]:
    rows = data.distance.itertuples(index=False)
    return {(start, end): distance for start, end, distance in rows}


def check_solution(
    data: Data,
    deliveries: list[dict[int, float]],
    routes: list[tuple[int, list[int]]],
) -> float:
    """Check a solution without GAMSPy, and return the total distance."""
    distances = find_distances(data)
    demand = dict(data.demand.itertuples(index=False))
    satellites = range(1, data.satellites + 1)
    total = 0.0

    assert len(routes) <= data.vans
    needed = dict.fromkeys(satellites, 0.0)
    for satellite, route in routes:
        load_of_van = sum(demand[customer] for customer in route)
        assert load_of_van <= data.van_capacity
        needed[satellite] += load_of_van
        total += sum(
            distances[step] for step in pairwise([satellite, *route, satellite])
        )
    assert sorted(c for _, route in routes for c in route) == sorted(demand)

    assert len(deliveries) <= data.trucks
    for delivery in deliveries:
        assert min(delivery.values()) >= -1e-6
        assert sum(delivery.values()) <= data.truck_capacity + 1e-6
        total += sum(distances[step] for step in pairwise([0, *delivery, 0]))
    for satellite in satellites:
        brought = sum(delivery.get(satellite, 0) for delivery in deliveries)
        assert brought == pytest.approx(needed[satellite])
    return total


def subsets(items) -> list[frozenset]:
    """Return all subsets, from small to large."""
    items = sorted(items)
    sizes = range(len(items) + 1)
    return [frozenset(c) for c in chain(*(combinations(items, size) for size in sizes))]


def find_shortest(data: Data) -> float:
    """Return the shortest total distance, or infinity, without GAMSPy."""
    distances = find_distances(data)
    demand = dict(data.demand.itertuples(index=False))
    satellites = range(1, data.satellites + 1)

    def tour(start: int, group: frozenset[int]) -> float:
        return min(
            sum(distances[step] for step in pairwise([start, *order, start]))
            for order in permutations(group)
        )

    # vans[s, group, n]: shortest way to serve a group from satellite s with n vans
    groups = subsets(demand)
    vans = {}
    for s in satellites:
        one = {
            group: tour(s, group)
            for group in groups[1:]
            if sum(demand[c] for c in group) <= data.van_capacity
        }
        for n, group in product(range(data.vans + 1), groups):
            if not group:
                vans[s, group, n] = 0.0
            elif n == 0:
                vans[s, group, n] = math.inf
            else:
                vans[s, group, n] = min(
                    (
                        one[part] + vans[s, group - part, n - 1]
                        for part in subsets(group)
                        if part in one and min(group) in part
                    ),
                    default=math.inf,
                )

    # Each truck goes to some of the satellites, or stays at the depot.
    stops = subsets(satellites)
    plans = [
        (sum(tour(0, part) for part in plan if part), plan)
        for plan in combinations_with_replacement(stops, data.trucks)
    ]

    def drive_trucks(needed: dict[int, int]) -> float:
        # The goods fit if the trucks that come to any of these satellites can bring
        # what they need together.
        return min(
            (
                distance
                for distance, plan in plans
                if all(
                    sum(needed[s] for s in some)
                    <= data.truck_capacity * sum(bool(part & some) for part in plan)
                    for some in stops
                )
            ),
            default=math.inf,
        )

    best = math.inf
    for choice in product(satellites, repeat=len(demand)):
        served = {
            s: frozenset(c for c, t in zip(demand, choice, strict=True) if t == s)
            for s in satellites
        }
        distance = min(
            sum(vans[s, served[s], n] for s, n in zip(satellites, split, strict=True))
            for split in product(range(data.vans + 1), repeat=data.satellites)
            if sum(split) <= data.vans
        )
        if distance < best:
            needed = {s: sum(demand[c] for c in served[s]) for s in satellites}
            best = min(best, distance + drive_trucks(needed))
    return best


def make_random(seed: int) -> Data:
    rng = random.Random(seed)
    satellites = rng.randint(2, 3)
    customers = range(satellites + 1, satellites + rng.randint(4, 5) + 1)
    points = [
        (rng.randint(0, 30), rng.randint(0, 30)) for _ in range(customers[-1] + 1)
    ]
    demand = [(customer, rng.randint(1, 9)) for customer in customers]
    total = sum(units for _, units in demand)
    trucks = rng.randint(2, 3)
    vans = rng.randint(2, 3)
    return Data(
        trucks=trucks,
        truck_capacity=math.ceil(total / trucks) + rng.choice([0, 2, 20]),
        vans=vans,
        van_capacity=max(9, math.ceil(total / vans) + rng.randint(0, 3)),
        satellites=satellites,
        demand=pd.DataFrame(demand, columns=["place", "demand"]),
        distance=pd.DataFrame(
            [
                (i, j, math.dist(points[i], points[j]))
                for i, j in permutations(range(len(points)), 2)
            ],
            columns=["start", "end", "distance"],
        ),
    )


def solve(model: gp.Model) -> float:
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser_with_distances():
    data = load("E-n13-k4-4")
    assert (data.trucks, data.truck_capacity) == (3, 15000)
    assert (data.vans, data.van_capacity) == (4, 6000)
    assert data.satellites == 2
    assert data.demand.iloc[0].tolist() == [3, 1200]
    assert data.demand.iloc[-1].tolist() == [14, 1100]
    assert len(data.distance) == 15 * 14
    assert find_distances(data)[0, 1] == 9


def test_parser_with_coordinates():
    data = load("E-n22-k4-s8-14")
    assert data.satellites == 2
    assert data.demand.iloc[0].tolist() == [3, 1100]
    assert data.demand.iloc[-1].tolist() == [23, 700]
    # The first satellite and the first customer
    assert find_distances(data)[1, 3] == pytest.approx(
        math.dist((142, 239), (151, 264))
    )


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("0 3 4\n3 0 5", "0 3 4\n2 0 5", "the same distance in both directions"),
        ("CUSTOMERS : 1", "CUSTOMERS : 2", "number of places"),
        ("2 7", "2 0", "a positive demand"),
    ],
)
def test_wrong_file(old, new, message):
    text = """SATELLITES : 1
CUSTOMERS : 1
L1CAPACITY : 9
L2CAPACITY : 8
L1FLEET: 1
L2FLEET: 1
EDGE_WEIGHT_SECTION
0 3 4
3 0 5
4 5 0
DEMAND_SECTION
0 0
1 0
2 7
DEPOT_SECTION
0
-1
EOF"""
    assert parse(text).demand.to_numpy().tolist() == [[2, 7]]
    # Many files have this name for the section.
    other = parse(text.replace("DEMAND_SECTION", "MAND_SECTION"))
    assert other.demand.to_numpy().tolist() == [[2, 7]]
    assert text.count(old) == 1
    with pytest.raises(ValueError, match=message):
        parse(text.replace(old, new))


# In these problems, two trucks bring goods to the same satellite.
@pytest.mark.parametrize("seed", [4002, 4006, 4016, 5006])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    shortest = find_shortest(data)
    assert solve(model) == pytest.approx(shortest)
    distance = check_solution(data, get_deliveries(model), get_routes(model))
    assert distance == pytest.approx(shortest)


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("E-n13-k4-4", Published(218, "table for set 1 in vrp2e.rar", integer=True)),
        ("E-n22-k4-s8-14", Published(384.96, "thesis of R. Roberti, Table 6.2")),
    ],
)
def test_published(name, reference):
    data = load(name)
    model = build_model(data)
    assert reference.matches(solve(model))
    distance = check_solution(data, get_deliveries(model), get_routes(model))
    assert reference.matches(distance)


def test_too_few_trucks():
    data = replace(make_random(4002), trucks=1)
    assert data.demand["demand"].sum() > data.truck_capacity
    model = build_model(data)
    model.solve()
    assert model.status in (
        gp.ModelStatus.InfeasibleGlobal,
        gp.ModelStatus.IntegerInfeasible,
    )
