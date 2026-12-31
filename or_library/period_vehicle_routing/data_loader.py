"""Read period vehicle routing problems, in the format of J.-F. Cordeau's files.

p01 to p32 are published problems. The file example is a small problem that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent
PERIOD_ROUTING = 1  # the number for this type of problem


@dataclass(frozen=True)
class Data:
    vehicles: int  # for each day
    capacity: int  # of each vehicle
    days: int
    places: pd.DataFrame  # place, x, y, demand: place 0 is the depot
    # Each plan is a set of days. A customer gets one of the plans that are allowed.
    plans: pd.DataFrame  # plan, day: the days on which a plan has a visit
    allowed: pd.DataFrame  # place, plan


def load(name: str) -> Data:
    """Load a problem by name, such as p14."""
    path = HERE / "data" / name if name == "example" else instances.locate(HERE, name)
    lines = path.read_text().splitlines()
    return parse([line.split() for line in lines if line.strip()])


def parse(rows: list[list[str]]) -> Data:
    kind, vehicles, customers, days = map(int, rows[0])
    limits = {tuple(map(int, row)) for row in rows[1 : days + 1]}
    if kind != PERIOD_ROUTING or len(rows) != 1 + days + 1 + customers:
        raise ValueError("This isn't a complete period vehicle routing problem")
    # For each day: the longest time for a route (0 means no limit) and the capacity
    (longest, capacity), *others = limits
    if longest != 0 or others:
        raise ValueError("The model needs equal capacities, and no time limits")

    places = []
    allowed = []
    for number, x, y, _, demand, _, count, *codes in rows[days + 1 :]:
        if len(codes) != int(count):
            raise ValueError(f"The number of plans for place {number} is wrong")
        if int(number) > 0 and int(demand) <= 0:
            raise ValueError("The model needs a positive demand for each customer")
        places.append((int(number), float(x), float(y), int(demand)))
        allowed += [(int(number), int(code)) for code in codes]

    # The code of a plan is a binary number with a digit for each day. With five days,
    # 10 is 01010, so the visits are on days 2 and 4.
    plans = [
        (code, day)
        for code in sorted({code for _, code in allowed})
        for day, digit in enumerate(f"{code:0{days}b}", start=1)
        if digit == "1"
    ]
    return Data(
        vehicles,
        capacity,
        days,
        pd.DataFrame(places, columns=["place", "x", "y", "demand"]),
        pd.DataFrame(plans, columns=["plan", "day"]),
        pd.DataFrame(allowed, columns=["place", "plan"]),
    )


def find_fixed_plan(
    days: int, plans: pd.DataFrame, allowed: pd.DataFrame
) -> tuple[int, int] | None:
    """Find a customer whose plan can be fixed without making the best routes longer.

    A shift moves all visits by the same number of days, and the last days become the
    first. Suppose that some shifts don't change which plans the customers can have. If
    they turn the first plan of a customer into each of its other plans, we can always
    shift the best routes so that this customer gets its first plan.
    """
    days_of = plans.groupby("plan")["day"].apply(frozenset)
    choices = {
        place: [days_of[plan] for plan in options]
        for place, options in allowed.groupby("place")["plan"]
    }

    def shift(visits: frozenset[int], step: int) -> frozenset[int]:
        return frozenset((day - 1 + step) % days + 1 for day in visits)

    steps = [
        step
        for step in range(days)
        if all(
            {shift(visits, step) for visits in options} == set(options)
            for options in choices.values()
        )
    ]
    # The more plans a customer has, the more solutions this leaves out.
    for place in sorted(choices, key=lambda place: -len(choices[place])):
        options = choices[place]
        shifted = {shift(options[0], step) for step in steps}
        if len(options) > 1 and shifted == set(options):
            first = allowed.loc[allowed["place"] == place, "plan"].iloc[0]
            return int(place), int(first)
    return None


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.places) - 1, data.days, data.vehicles, data.capacity)
