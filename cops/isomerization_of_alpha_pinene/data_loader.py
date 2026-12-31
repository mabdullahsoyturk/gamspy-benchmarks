"""Data of the alpha-pinene problem.

COPS has no instance files. It has one set of measurements, and an instance is the
number of intervals that the time is divided into.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.collocation import Grid, make_grid

HERE = Path(__file__).parent
REACTIONS = [
    ("1", "alpha-pinene", "dipentene"),
    ("2", "alpha-pinene", "allo-ocimene"),
    ("3", "allo-ocimene", "pyronene"),
    ("4", "allo-ocimene", "dimer"),
    ("5", "dimer", "allo-ocimene"),
]


@dataclass(frozen=True)
class Data:
    intervals: int
    grid: Grid  # the numbers that describe the collocation method
    reactions: pd.DataFrame  # reaction, from, to
    start: pd.Series  # substance -> amount at time 0
    measured: pd.DataFrame  # time in minutes, substance, amount


def load(intervals: str | int) -> Data:
    """Load the problem with the given number of intervals, such as 100."""
    table = pd.read_csv(HERE / "data" / "measurements.csv", index_col="time")
    times = table.index[1:]  # the first row is the start
    return Data(
        intervals=int(intervals),
        grid=make_grid(end=times[-1], intervals=int(intervals), points=3, times=times),
        reactions=pd.DataFrame(REACTIONS, columns=["reaction", "from", "to"]),
        start=table.iloc[0],
        measured=table.loc[times].stack().reset_index(),
    )
