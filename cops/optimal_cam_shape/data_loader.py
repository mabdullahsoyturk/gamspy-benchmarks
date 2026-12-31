"""Data of the optimal cam shape problem.

COPS has no instance files. It defines one cam, and an instance is the number of
directions in which its radius can be chosen.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    directions: int
    smallest: float = 1.0  # radius of the round part of the cam
    largest: float = 2.0  # radius at the tip
    slope: float = 1.5  # most that the radius can change per radian
    valve: float = 1.0  # size of the valve


def load(directions: str | int) -> Data:
    """Load the cam with the given number of directions, such as 800."""
    return Data(directions=int(directions))
