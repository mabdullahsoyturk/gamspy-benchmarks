"""Data of the crude oil scheduling problem.

The numbers are from the files `LeeCrudeOil1.gms`, `LeeCrudeOil2.gms` and
`LeeCrudeOil4.gms` of S. Mouret and I. E. Grossmann on minlp.org. Amounts are in
thousands of barrels.
"""

import itertools
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
# Days, number of distillations, and slowest distillation in a day
PLANS = {"lee1": (8, 3, 5), "lee2": (10, 5, 5), "lee4": (15, 7, 2)}
MAX_RATE = 50  # of all operations in a day


@dataclass(frozen=True)
class Data:
    """The numbers of one instance.

    An operation moves oil from a vessel to a storage tank, from there to a charging
    tank, or from there to a distillation unit.
    """

    days: float
    distillations: int  # number of distillation operations in the schedule
    crudes: pd.DataFrame  # value of each crude, and its properties
    vessels: pd.DataFrame  # day of arrival, crude and amount
    tanks: pd.DataFrame  # least and most amount, and the first crude and its amount
    blends: pd.DataFrame  # demand and limits of the properties for each charging tank
    operations: pd.DataFrame  # start, end, largest volume, rates, how often it can be
    groups: dict[str, list[str]]  # operations that can't happen at the same time


def load(name: str = "lee1") -> Data:
    if name not in PLANS:
        raise ValueError(f"Unknown instance: {name}")
    days, distillations, slowest = PLANS[name]
    crudes, vessels, tanks, blends, operations = (
        pd.read_csv(DATA / name / f"{table}.csv")
        for table in ("crudes", "vessels", "tanks", "blends", "operations")
    )
    operations.index = operations["start"] + "-" + operations["end"]
    distills = operations["start"].isin(blends["tank"])
    operations["least_rate"] = distills * slowest
    operations["most_rate"] = MAX_RATE
    return Data(
        days=days,
        distillations=distillations,
        crudes=crudes.set_index("crude"),
        vessels=vessels.set_index("vessel"),
        tanks=tanks.set_index("tank"),
        blends=blends.set_index("tank"),
        operations=operations,
        groups=find_groups(operations, list(vessels["vessel"]), list(blends["tank"])),
    )


def find_groups(
    operations: pd.DataFrame, vessels: list[str], charging: list[str]
) -> dict[str, list[str]]:
    """Find the groups of operations that can't happen at the same time."""
    start, end = operations["start"], operations["end"]
    groups = [start.isin(vessels)]  # only one vessel can unload
    groups += [end == unit for unit in end[start.isin(charging)].unique()]
    for fills, leaves in itertools.product(operations.index, repeat=2):
        # A tank can't be filled while oil leaves it. A charging tank also feeds only
        # one distillation unit at a time.
        tank = start[leaves]
        if end[fills] == tank:
            out = start == tank if tank in charging else start.index == leaves
            groups.append(out | (start.index == fills))
    members = {tuple(operations.index[group]) for group in groups}
    return {" ".join(group): list(group) for group in sorted(members)}
