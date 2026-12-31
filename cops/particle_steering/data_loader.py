"""Data of the particle steering problem.

COPS has no instance files. It defines one flight, and an instance is the number of
intervals that the time is divided into.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    intervals: int
    thrust: float = 100  # acceleration, always the same
    height: float = 5  # height to reach at the end
    speed: float = 45  # horizontal speed to reach at the end


def load(intervals: str | int) -> Data:
    """Load the problem with the given number of intervals, such as 200."""
    return Data(intervals=int(intervals))
