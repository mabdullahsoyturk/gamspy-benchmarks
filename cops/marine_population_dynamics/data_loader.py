"""Data of the marine population dynamics problem.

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
    stages: list[str]  # stages of life, in order
    measured: pd.DataFrame  # time, stage, number of animals


def load(intervals: str | int) -> Data:
    """Load the problem with the given number of intervals, such as 100."""
    table = pd.read_csv(HERE / "data" / "measurements.csv", index_col="time")
    times = table.index
    return Data(
        intervals=int(intervals),
        grid=make_grid(end=times[-1], intervals=int(intervals), points=1, times=times),
        stages=list(table.columns),
        measured=table.stack().reset_index(),
    )
