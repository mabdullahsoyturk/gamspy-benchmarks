import math
import random
from itertools import combinations, pairwise, product

import pandas as pd
import pytest

from common.reference import Proven, Published
from or_library.period_traveling_salesman.data_loader import Data, load, parse
from or_library.period_traveling_salesman.gamspy_model import build_model, solve


def find_plans(data: Data) -> dict[int, list[set[int]]]:
    """Return the sets of days that each customer can have."""
    days = data.plans.groupby("plan")["day"].apply(set)
    return {
        place: [days[plan] for plan in plans]
        for place, plans in data.allowed.groupby("place")["plan"]
    }


def measure(data: Data, tour: list[int]) -> float:
    points = [(row.x, row.y) for row in data.places.itertuples()]
    return sum(math.dist(points[a], points[b]) for a, b in pairwise([0, *tour, 0]))


def check_tours(data: Data, tours: dict[int, list[int]]) -> float:
    """Check the tours without GAMSPy, and return the total distance."""
    assert list(tours) == list(range(1, data.days + 1))
    assert all(tours.values()), "each day needs a tour"
    assert all(len(set(tour)) == len(tour) for tour in tours.values())
    for customer, plans in find_plans(data).items():
        assert {day for day, tour in tours.items() if customer in tour} in plans
    return sum(measure(data, tour) for tour in tours.values())


def find_shortest(data: Data) -> float:
    """Return the shortest total distance without GAMSPy, by trying all plans."""
    points = [(row.x, row.y) for row in data.places.itertuples()]
    plans = find_plans(data)
    shortest = {(): math.inf}  # each day needs a tour
    # paths[group, last]: shortest path from the depot through a group to its last place
    paths = {}
    for size in range(1, len(plans) + 1):
        for group in combinations(sorted(plans), size):
            for last in group:
                before = tuple(c for c in group if c != last)
                paths[group, last] = min(
                    (
                        paths[before, c] + math.dist(points[c], points[last])
                        for c in before
                    ),
                    default=math.dist(points[0], points[last]),
                )
            shortest[group] = min(
                paths[group, last] + math.dist(points[last], points[0])
                for last in group
            )
    return min(
        sum(
            shortest[
                tuple(c for c, days in zip(plans, choice, strict=True) if d in days)
            ]
            for d in range(1, data.days + 1)
        )
        for choice in product(*plans.values())
    )


def make_random(seed: int) -> Data:
    rng = random.Random(seed)
    days = rng.randint(2, 4)
    # No customer needs a visit on each day, so a day could stay empty.
    codes = [code for code in range(1, 2**days) if code.bit_count() < days]
    allowed = [
        (place, code)
        for place in range(1, 8)
        for code in rng.sample(codes, rng.randint(1, min(3, len(codes))))
    ]
    return Data(
        days=days,
        places=pd.DataFrame(
            [(i, rng.randint(-20, 20), rng.randint(-20, 20)) for i in range(8)],
            columns=["place", "x", "y"],
        ),
        plans=pd.DataFrame(
            [(c, day + 1) for c in codes for day in range(days) if c >> day & 1],
            columns=["plan", "day"],
        ),
        allowed=pd.DataFrame(allowed, columns=["place", "plan"]),
    )


@pytest.mark.download
def test_parser():
    data = load("p01")
    assert data.days == 2
    assert len(data.places) == 51
    assert data.places.iloc[0].tolist() == [0, 30, 40]
    assert data.places.iloc[-1].tolist() == [50, 56, 37]
    # Each customer has one visit, on either day.
    assert data.plans.to_numpy().tolist() == [[1, 2], [2, 1]]
    assert len(data.allowed) == 100


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("1 1 1 2", "2 1 1 2", "one vehicle for each day, without limits"),
        ("1 1 1 2", "1 2 1 2", "one vehicle for each day, without limits"),
        ("1 1 1 2", "1 1 2 2", "one vehicle for each day, without limits"),
        ("2 0 0 0 0 0", "2 0 0 0 9 0", "one vehicle for each day, without limits"),
        ("0 1 2 1 2", "0 1 3 1 2", "number of plans for place 1 is wrong"),
    ],
)
def test_wrong_file(old, new, message):
    # One customer needs a visit on one of two days.
    text = "1 1 1 2 0 0 0 0 0 0 0 0 0 0 0 1 3 4 0 0 1 2 1 2"

    def split(text: str) -> list[list[str]]:
        words = text.split()
        ends = [0, 4, 6, 8, 15, len(words)]
        return [words[start:end] for start, end in pairwise(ends)]

    assert parse(split(text)).days == 2
    assert text.count(old) == 1
    with pytest.raises(ValueError, match=message):
        parse(split(text.replace(old, new)))


@pytest.mark.parametrize("seed", [8007, 8586, 9004])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    tours = solve(model)
    shortest = find_shortest(data)
    assert model.objective_value == pytest.approx(shortest)
    assert check_tours(data, tours) == pytest.approx(shortest)


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("example", Proven(471.0275, "our own solve")),
        pytest.param(
            "p01",
            Published(432.10, "Hemmelmayr, Doerner and Hartl (2009), Table 13"),
            marks=[pytest.mark.download, pytest.mark.full_license],
        ),
    ],
)
def test_reference_values(name, reference):
    data = load(name)
    model = build_model(data)
    tours = solve(model)
    assert reference.matches(model.objective_value)
    assert reference.matches(check_tours(data, tours))


def test_example():
    # find_shortest tries all plans, and needs no solver.
    assert find_shortest(load("example")) == pytest.approx(471.0275)
