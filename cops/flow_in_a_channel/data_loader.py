"""Data of the flow in a channel problem.

COPS has no instance files. It defines one flow, and an instance is the number of
intervals that the channel is divided into.
"""

from dataclasses import dataclass

from common.collocation import Grid, make_grid


@dataclass(frozen=True)
class Data:
    intervals: int
    grid: Grid  # the numbers that describe the collocation method
    reynolds: float  # Reynolds number of the flow


def load(intervals: str | int, reynolds: str | float = 10) -> Data:
    """Load the problem with the given number of intervals, such as 200."""
    return Data(
        intervals=int(intervals),
        grid=make_grid(end=1, intervals=int(intervals), points=4),
        reynolds=float(reynolds),
    )
