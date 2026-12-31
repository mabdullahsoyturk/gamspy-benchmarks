"""Read OR-Library files for site-dependent multi-trip period routing.

The file example.txt is a small problem that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    days: int
    travel_time: float  # for each unit of distance
    load_time: float  # for each unit of goods, at the depot
    vehicles: pd.DataFrame  # vehicle, capacity, longest_day, cost (per distance)
    # place, x, y, demand, unload_time (for each unit of goods): place 0 is the depot
    places: pd.DataFrame
    # Each plan is a set of days. A customer gets one of the plans that are allowed.
    plans: pd.DataFrame  # plan, day: the days on which a plan has a visit
    allowed: pd.DataFrame  # place, plan
    access: pd.DataFrame  # place, vehicle: vehicles that can visit a customer


def load(name: str) -> Data:
    """Load a problem by name, such as sdmtpvrp1."""
    if name == "example":
        path = HERE / "data" / "example.txt"
    else:
        path = instances.locate(HERE, name)
    lines = path.read_text().splitlines()
    return parse([line.split() for line in lines if line.strip()])


def parse(rows: list[list[str]]) -> Data:
    customers, days, plan_count, _, vehicle_count = map(int, rows[0][:5])
    depot, *rest = rows[1:]
    vehicle_rows = rest[:vehicle_count]
    customer_rows = rest[vehicle_count : vehicle_count + customers]
    plan_rows = rest[vehicle_count + customers :]
    if len(customer_rows) != customers or len(plan_rows) != plan_count:
        raise ValueError("The problem isn't complete")

    vehicles = [
        (number, int(row[1]), float(row[2]), float(row[3]))
        for number, row in enumerate(vehicle_rows, start=1)
    ]
    types = [int(row[0]) for row in vehicle_rows]
    places = [(0, float(depot[0]), float(depot[1]), 0, 0.0)]
    allowed = []
    access = []
    for number, row in enumerate(customer_rows, start=1):
        x, y, demand, unload_time, _, count, *numbers = row
        places.append((number, float(x), float(y), int(demand), float(unload_time)))
        plans = numbers[: int(count)]
        type_count, *allowed_types = map(int, numbers[int(count) :])
        if len(allowed_types) != type_count:
            raise ValueError(f"The number of vehicle types for {number} is wrong")
        if int(demand) <= 0:
            raise ValueError("The model needs a positive demand for each customer")
        allowed += [(number, int(plan)) for plan in plans]
        access += [
            (number, vehicle)
            for vehicle, kind in enumerate(types, start=1)
            if kind in allowed_types
        ]
    return Data(
        days,
        float(rows[0][5]),
        float(depot[2]),
        pd.DataFrame(vehicles, columns=["vehicle", "capacity", "longest_day", "cost"]),
        pd.DataFrame(places, columns=["place", "x", "y", "demand", "unload_time"]),
        pd.DataFrame(
            [
                (number, int(day))
                for number, (_, *plan_days) in enumerate(plan_rows, start=1)
                for day in plan_days
            ],
            columns=["plan", "day"],
        ),
        pd.DataFrame(allowed, columns=["place", "plan"]),
        pd.DataFrame(access, columns=["place", "vehicle"]),
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.places) - 1, data.days, len(data.vehicles))
