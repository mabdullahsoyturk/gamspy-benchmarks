"""Read OR-Library files for the fixed routes problem.

The files fixed1 to fixed10 only have the demands. The distances come from the vehicle
routing problems on which they are based.
"""

import math
from dataclasses import dataclass
from itertools import combinations, product
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent

# The file with the distances. It has the capacity too, or we give it here.
BASES = {
    "fixed1": ("vrp1", 3),
    "fixed2": ("vrp2", 6000),
    "fixed6": ("vrp6", 140),
    "fixed8": ("vrpnc1", None),
    "fixed9": ("vrpnc2", None),
    "fixed10": ("vrpnc3", None),
}
UNIT = 100  # The average demand on one day is about 100 times the demand in the base.


@dataclass(frozen=True)
class Data:
    capacity: int
    demand: pd.DataFrame  # place, day, demand: only for customers
    distance: pd.DataFrame  # start, end, distance: each pair once, with start < end


def load(name: str) -> Data:
    """Load a problem by name, such as fixed1."""
    if name not in BASES:
        raise ValueError(f"Unknown problem {name}. Use one of {', '.join(BASES)}")
    base, capacity = BASES[name]
    text = instances.locate(HERE, base).read_text()
    if capacity:
        distance = parse_table(text)
    else:
        capacity, distance = parse_coordinates(text)
    demand = parse_demand(instances.locate(HERE, name).read_text())
    if set(demand["place"]) != set(distance["end"]):
        raise ValueError(f"{name} and {base} don't have the same customers")
    return Data(UNIT * capacity, demand, distance)


def parse_demand(text: str) -> pd.DataFrame:
    customers, days, *numbers = map(int, text.split())
    if len(numbers) != customers * days or min(numbers) <= 0:
        raise ValueError("Each customer needs a positive demand on each day")
    pairs = product(range(1, customers + 1), range(1, days + 1))
    return pd.DataFrame(
        [(*pair, demand) for pair, demand in zip(pairs, numbers, strict=True)],
        columns=["place", "day", "demand"],
    )


def parse_table(text: str) -> pd.DataFrame:
    """Read a table with the distances from each customer to all places before it."""
    numbers = iter(map(int, text.split()))
    distances = []
    for end in numbers:
        next(numbers)  # the demand in the base problem
        distances += [(start, end, next(numbers)) for start in range(end)]
    return pd.DataFrame(distances, columns=["start", "end", "distance"])


def parse_coordinates(text: str) -> tuple[int, pd.DataFrame]:
    """Read the capacity and the coordinates, and calculate the distances."""
    first, *rows = [line.split() for line in text.splitlines() if line.strip()]
    points = [(float(x), float(y)) for x, y, *_ in rows]  # the depot comes first
    distances = [
        (i, j, math.dist(points[i], points[j]))
        for i, j in combinations(range(len(points)), 2)
    ]
    return int(first[1]), pd.DataFrame(distances, columns=["start", "end", "distance"])


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in BASES:
        data = load(name)
        totals = data.demand.groupby("day")["demand"].sum() / data.capacity
        print(name, data.demand["place"].max(), data.capacity, totals.round(2).tolist())
