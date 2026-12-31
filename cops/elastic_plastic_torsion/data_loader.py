"""Data of the elastic-plastic torsion problem.

COPS has no instance files. It defines one cylinder, and an instance is the number of
grid points inside its cross-section, across and up.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    across: int
    up: int
    twist: float = 5  # torsion angle for each unit of length


def load(across: str | int, up: str | int) -> Data:
    """Load the problem for a grid, such as 50 points across and 100 points up."""
    return Data(across=int(across), up=int(up))
