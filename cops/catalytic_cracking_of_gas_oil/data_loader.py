"""Data of the catalytic cracking of gas oil problem.

COPS has no instance files. It has one set of measurements, and an instance is the
number of intervals that the time is divided into.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.collocation import Grid, make_grid

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    intervals: int
    grid: Grid  # the numbers that describe the collocation method
    start: pd.Series  # substance -> amount at time 0
    measured: pd.DataFrame  # time, substance, amount


def load(intervals: str | int) -> Data:
    """Load the problem with the given number of intervals, such as 100."""
    table = pd.read_csv(HERE / "data" / "measurements.csv", index_col="time")
    times = table.index
    return Data(
        intervals=int(intervals),
        grid=make_grid(end=times[-1], intervals=int(intervals), points=4, times=times),
        start=table.iloc[0],
        measured=table.stack().reset_index(),
    )
