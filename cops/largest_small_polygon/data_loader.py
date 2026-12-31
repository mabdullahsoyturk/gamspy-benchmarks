"""Data of the largest small polygon problem.

COPS has no instance files. An instance is the number of sides of the polygon.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    sides: int


def load(sides: str | int) -> Data:
    """Load the polygon with the given number of sides, such as 10."""
    return Data(sides=int(sides))
