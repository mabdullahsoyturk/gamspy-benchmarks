"""Read OR-Library files for the fixed areas problem.

The files area1 to area6 only have the demands. The coordinates and the capacity come
from the vehicle routing problems on which they are based.
"""

import math
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent

BASES = {
    "area1": "vrpnc1",
    "area2": "vrpnc2",
    "area3": "vrpnc3",
    "area4": "vrpnc1",
    "area5": "vrpnc2",
    "area6": "vrpnc3",
}
UNIT = 100  # The average demand on one day is about 100 times the demand in the base.


@dataclass(frozen=True)
class Data:
    vehicles: int  # the largest number of areas
    capacity: int
    days: int
    places: pd.DataFrame  # place, x, y: place 0 is the depot
    demand: pd.DataFrame  # place, day, demand: only where there is a demand


def load(name: str) -> Data:
    """Load a problem by name, such as area1 or area1-25-5.

    area1-25-5 has only the first 25 customers and the first 5 days of area1.
    """
    file, *part = name.split("-")
    if file not in BASES or len(part) not in (0, 2):
        raise ValueError("Use a name such as area1 or area1-25-5")
    demand_text = instances.locate(HERE, file).read_text()
    base_text = instances.locate(HERE, BASES[file]).read_text()
    return parse(demand_text, base_text, *map(int, part))


def parse(demand_text: str, base_text: str, customers: int = 0, days: int = 0) -> Data:
    all_customers, all_days, *numbers = map(int, demand_text.split())
    first, *rows = [line.split() for line in base_text.splitlines() if line.strip()]
    if len(numbers) != all_customers * all_days or len(rows) != all_customers + 1:
        raise ValueError("The files don't have the numbers that they state")
    if min(numbers) < 0:
        raise ValueError("A demand can't be negative")
    customers = customers or all_customers
    days = days or all_days
    if customers > all_customers or days > all_days:
        raise ValueError(
            f"There are only {all_customers} customers and {all_days} days"
        )

    demand = pd.DataFrame(
        [
            (place, day, numbers[(place - 1) * all_days + day - 1])
            for place in range(1, customers + 1)
            for day in range(1, days + 1)
        ],
        columns=["place", "day", "demand"],
    ).query("demand > 0")
    capacity = UNIT * int(first[1])
    busiest = demand.groupby("day")["demand"].sum().max()
    return Data(
        # One more than the least number that can carry the demand of the busiest day
        vehicles=math.ceil(busiest / capacity) + 1,
        capacity=capacity,
        days=days,
        places=pd.DataFrame(
            [(i, float(x), float(y)) for i, (x, y, *_) in enumerate(rows)],
            columns=["place", "x", "y"],
        ).head(customers + 1),
        demand=demand,
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in BASES:
        data = load(name)
        print(name, len(data.places) - 1, data.days, data.vehicles, data.capacity)
