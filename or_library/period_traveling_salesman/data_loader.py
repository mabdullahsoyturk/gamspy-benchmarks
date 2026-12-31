"""Read period traveling salesman problems, in the format of J.-F. Cordeau's files.

p01 to p23 and pr01 to pr10 are published problems. The file example is a small problem
that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent
PERIOD_ROUTING = 1  # the number for this type of problem


@dataclass(frozen=True)
class Data:
    days: int
    places: pd.DataFrame  # place, x, y: place 0 is the depot
    # Each plan is a set of days. A customer gets one of the plans that are allowed.
    plans: pd.DataFrame  # plan, day: the days on which a plan has a visit
    allowed: pd.DataFrame  # place, plan


def load(name: str) -> Data:
    """Load a problem by name, such as p01."""
    path = HERE / "data" / name if name == "example" else instances.locate(HERE, name)
    lines = path.read_text().splitlines()
    return parse([line.split() for line in lines if line.strip()])


def parse(rows: list[list[str]]) -> Data:
    kind, vehicles, customers, days = map(int, rows[0])
    if (
        (kind, vehicles) != (PERIOD_ROUTING, 1)
        or any(row != ["0", "0"] for row in rows[1 : days + 1])
        or len(rows) != 1 + days + 1 + customers
    ):
        raise ValueError("The model needs one vehicle for each day, without limits")

    places = []
    allowed = []
    for number, x, y, _, _, _, count, *codes in rows[days + 1 :]:
        if len(codes) != int(count):
            raise ValueError(f"The number of plans for place {number} is wrong")
        places.append((int(number), float(x), float(y)))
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
        days,
        pd.DataFrame(places, columns=["place", "x", "y"]),
        pd.DataFrame(plans, columns=["plan", "day"]),
        pd.DataFrame(allowed, columns=["place", "plan"]),
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.places) - 1, data.days, len(data.allowed))
