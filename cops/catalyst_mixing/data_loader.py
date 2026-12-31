"""Data of the catalyst mixing problem.

COPS has no instance files. It defines one tube, and an instance is the number of
intervals that its length is divided into.
"""

from dataclasses import dataclass

from common.collocation import Grid, make_grid


@dataclass(frozen=True)
class Data:
    intervals: int
    grid: Grid  # the numbers that describe the collocation method
    back: float = 10  # how much faster the first reaction is in the other direction


def load(intervals: str | int) -> Data:
    """Load the problem with the given number of intervals, such as 100."""
    # The tube has the length 1.
    return Data(int(intervals), make_grid(end=1, intervals=int(intervals), points=3))
