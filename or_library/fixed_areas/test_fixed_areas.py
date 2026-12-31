import math
import random
from itertools import combinations, pairwise, permutations

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven
from or_library.fixed_areas.data_loader import Data, load, parse
from or_library.fixed_areas.gamspy_model import build_model, get_areas, get_tours


def find_demands(data: Data) -> dict[int, dict[int, int]]:
    """Return the customers with a demand on each day, and their demands."""
    demands = {day: {} for day in range(1, data.days + 1)}
    for place, day, demand in data.demand.itertuples(index=False):
        demands[day][place] = demand
    return demands


def measure(data: Data, tour: tuple[int, ...] | list[int]) -> float:
    points = data.places[["x", "y"]].to_numpy()
    return sum(math.dist(points[a], points[b]) for a, b in pairwise([0, *tour, 0]))


def check_solution(
    data: Data, areas: list[list[int]], tours: dict[int, list[list[int]]]
) -> float:
    """Check a solution without GAMSPy, and return the average distance for each day."""
    assert len(areas) <= data.vehicles
    assert sorted(c for area in areas for c in area) == list(range(1, len(data.places)))
    demands = find_demands(data)
    assert list(tours) == list(demands)
    for day, demand in demands.items():
        assert sorted(c for tour in tours[day] for c in tour) == sorted(demand)
        for area in areas:
            assert sum(demand.get(c, 0) for c in area) <= data.capacity
        for tour in tours[day]:
            assert any(set(tour) <= set(area) for area in areas)
    total = sum(measure(data, tour) for day in tours.values() for tour in day)
    return total / data.days


def find_tour(data: Data, customers: set[int]) -> float:
    """Return the length of the shortest tour through these customers."""
    return min(measure(data, order) for order in permutations(customers))


def find_shortest(data: Data) -> float:
    """Return the shortest average distance, or infinity, without GAMSPy."""
    demands = find_demands(data)
    customers = range(1, len(data.places))
    groups = [
        frozenset(group)
        for size in range(len(customers) + 1)
        for group in combinations(customers, size)
    ]
    areas = {
        group: sum(
            find_tour(data, group & demand.keys()) for demand in demands.values()
        )
        for group in groups[1:]
        if all(
            sum(demand.get(c, 0) for c in group) <= data.capacity
            for demand in demands.values()
        )
    }
    # best[group]: shortest total distance if a number of areas have these customers
    best = {group: math.inf for group in groups} | {frozenset(): 0.0}
    for _ in range(data.vehicles):
        best = {
            group: min(
                (
                    distance + best[group - area]
                    for area, distance in areas.items()
                    if area <= group and min(group) in area
                ),
                default=0.0 if not group else math.inf,
            )
            for group in groups
        }
    return best[frozenset(customers)] / data.days


def make_random(seed: int) -> Data:
    rng = random.Random(seed)
    days = rng.randint(2, 4)
    demand = [
        (place, day, rng.randint(1, 12))
        for place in range(1, 8)
        for day in range(1, days + 1)
        if rng.random() < 0.6
    ]
    return Data(
        vehicles=rng.randint(2, 4),
        capacity=20,
        days=days,
        places=pd.DataFrame(
            [(i, rng.randint(-20, 20), rng.randint(-20, 20)) for i in range(8)],
            columns=["place", "x", "y"],
        ),
        demand=pd.DataFrame(demand, columns=["place", "day", "demand"]),
    )


def solve(model: gp.Model) -> float:
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("area1")
    assert data.capacity == 16000
    assert data.vehicles == 4
    assert data.days == 100
    assert data.places.iloc[0].tolist() == [0, 30, 40]
    assert data.places.iloc[-1].tolist() == [50, 56, 37]
    # Customer 1 has no demand on day 1, and 677 on day 2.
    assert data.demand.iloc[0].tolist() == [1, 2, 677]
    assert data.demand["day"].max() == 100


def test_part():
    whole = load("area1")
    part = load("area1-25-5")
    assert (len(part.places), part.days) == (26, 5)
    # Less demand needs fewer vehicles.
    assert part.vehicles == 3
    expected = whole.demand.query("place <= 25 and day <= 5")
    assert part.demand.to_numpy().tolist() == expected.to_numpy().tolist()


@pytest.mark.parametrize(
    ("demand", "message"),
    [("1 2 5", "numbers"), ("2 1 5 6", "numbers"), ("1 2 5 -1", "negative")],
)
def test_wrong_file(demand, message):
    base = "1 160 999999 0\n 30 40\n 37 52 7\n"
    assert parse("1 2 5 0", base).demand.to_numpy().tolist() == [[1, 1, 5]]
    with pytest.raises(ValueError, match=message):
        parse(demand, base)


# In 3016 and 3018, the solution would be shorter with one more vehicle.
@pytest.mark.parametrize("seed", [3000, 3003, 3016, 3018])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    shortest = find_shortest(data)
    assert solve(model) == pytest.approx(shortest)
    distance = check_solution(data, get_areas(model), get_tours(model))
    assert distance == pytest.approx(shortest)


def test_part_of_area1():
    data = load("area1-25-5")
    model = build_model(data)
    reference = Proven(195.1216, "our own solve")
    assert reference.matches(solve(model))
    distance = check_solution(data, get_areas(model), get_tours(model))
    assert reference.matches(distance)


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("area1-25-101", "only"),
        ("area1-51-5", "only"),
        ("area1-25", "name"),
        ("area7", "name"),
    ],
)
def test_wrong_name(name, message):
    with pytest.raises(ValueError, match=message):
        load(name)
