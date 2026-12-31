"""Data of the hanging chain problem.

COPS has no instance files. It defines one chain, and an instance is the number of
intervals that the chain is divided into.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    intervals: int
    length: float = 4  # length of the chain
    left: float = 1  # height of the left end, at position 0
    right: float = 3  # height of the right end, at position 1


def load(intervals: str | int) -> Data:
    """Load the chain with the given number of intervals, such as 400."""
    return Data(intervals=int(intervals))
