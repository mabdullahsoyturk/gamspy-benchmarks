"""Data of the farm layout problem.

An instance only has the areas of the fields and limits on the lengths. The numbers are
from the farm layout example of Pyomo.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    areas: list[float]  # of the fields
    least_side: float  # of a field
    most_side: float  # of the farm


INSTANCES = {
    "flay02": Data([40, 50], 1, 30),
    "flay03": Data([40, 50, 60], 1, 30),
    "flay04": Data([40, 50, 60, 35], 3, 100),
    "flay05": Data([40, 50, 60, 35, 75], 1, 30),
    "flay06": Data([40, 50, 60, 35, 75, 20], 1, 30),
}


def load(name: str = "flay03") -> Data:
    return INSTANCES[name]
