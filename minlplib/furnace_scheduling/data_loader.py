"""Data of the furnace scheduling problem.

The numbers are from the model `csched` in the GAMS Model Library and its files
`csched1.inc` and `csched2.inc`. The tables have a row for each furnace and a column for
each feed.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    changeover: pd.DataFrame  # days to clean the furnace before a run
    speed: pd.DataFrame  # tons processed in a day
    lasting: pd.DataFrame  # part of the feed that is converted at any time
    fading: pd.DataFrame  # part that is converted in addition in a clean furnace
    decay: pd.DataFrame  # how fast that addition fades in a day
    price: pd.DataFrame  # value of a converted ton
    cleaning_cost: pd.DataFrame
    least_flow: pd.Series  # tons of a feed that arrive in a day, at least
    most_flow: pd.Series  # the same, at most
    most_runs: int  # of a feed in a furnace in one cycle
    most_days: float  # of a feed in a furnace in one cycle
    # The source counts this many runs for each feed that a furnace doesn't process.
    # Only the comparison with the published values needs it.
    unused_runs: float = 0


INSTANCES = ["csched1", "csched2", "csched2a"]


def load(name: str = "csched1", unused_runs: float = 0) -> Data:
    """Load an instance by its name."""
    if name == "csched1":
        return Data(
            changeover=_table([[2, 3, 3]]),
            speed=_table([[1300, 1000, 1100]]),
            lasting=_table([[0.18, 0.1, 0.12]]),
            fading=_table([[0.2, 0.18, 0.19]]),
            decay=_table([[0.1, 0.13, 0.09]]),
            price=_table([[160, 90, 120]]),
            cleaning_cost=_table([[100, 90, 80]]),
            least_flow=pd.Series([350, 300, 300], index=list("ABC")),
            most_flow=pd.Series([650, 600, 600], index=list("ABC")),
            most_runs=20,
            most_days=150,
            unused_runs=unused_runs,
        )
    return Data(
        changeover=_table(
            [
                [2, 3, 3, 3, 1, 2, 3],
                [3, 1, 2, 2, 2, 1, 1],
                [1, 3, 1, 1, 2, 1, 2],
                [2, 1, 3, 2, 2, 1, 1],
            ]
        ),
        speed=_table(
            [
                [1300, 1200, 1100, 800, 1300, 300, 700],
                [1100, 1050, 1000, 1000, 1200, 400, 600],
                [900, 800, 800, 1200, 1000, 300, 850],
                [1200, 1000, 800, 700, 1200, 400, 600],
            ]
        ),
        lasting=_table(
            [
                [0.20, 0.18, 0.21, 0.20, 0.30, 0.26, 0.16],
                [0.21, 0.19, 0.23, 0.25, 0.31, 0.27, 0.17],
                [0.19, 0.18, 0.21, 0.23, 0.30, 0.25, 0.18],
                [0.20, 0.19, 0.21, 0.24, 0.31, 0.26, 0.17],
            ]
        ),
        fading=_table(
            [
                [0.30, 0.40, 0.35, 0.32, 0.29, 0.35, 0.31],
                [0.32, 0.38, 0.33, 0.31, 0.28, 0.40, 0.34],
                [0.31, 0.35, 0.36, 0.36, 0.29, 0.37, 0.31],
                [0.31, 0.36, 0.35, 0.36, 0.28, 0.39, 0.32],
            ]
        ),
        decay=_table(
            [
                [0.10, 0.20, 0.10, 0.20, 0.23, 0.34, 0.20],
                [0.20, 0.10, 0.20, 0.25, 0.29, 0.27, 0.30],
                [0.30, 0.20, 0.30, 0.27, 0.28, 0.29, 0.25],
                [0.20, 0.20, 0.15, 0.25, 0.29, 0.22, 0.28],
            ]
        ),
        price=_table(
            [
                [123, 105, 110, 123, 105, 110, 120],
                [114, 132, 129, 114, 132, 129, 113],
                [110, 122, 120, 110, 122, 120, 117],
                [120, 125, 129, 115, 115, 128, 115],
            ]
        ),
        cleaning_cost=_table(
            [
                [100, 90, 80, 75, 90, 93, 78],
                [80, 85, 75, 90, 94, 78, 70],
                [90, 90, 90, 85, 93, 92, 75],
                [80, 90, 85, 80, 92, 85, 72],
            ]
        ),
        least_flow=pd.Series(
            [300, 400, 300, 500, 500, 100, 600], index=list("ABCDEFG")
        ),
        most_flow=pd.Series([600, 700, 600, 800, 800, 400, 900], index=list("ABCDEFG")),
        most_runs={"csched2": 10, "csched2a": 4}[name],
        most_days=100,
        unused_runs=unused_runs,
    )


def _table(rows: list[list[float]]) -> pd.DataFrame:
    furnaces = [f"furnace-{number}" for number in range(1, len(rows) + 1)]
    return pd.DataFrame(rows, index=furnaces, columns=list("ABCDEFG")[: len(rows[0])])
