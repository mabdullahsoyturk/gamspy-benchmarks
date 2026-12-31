"""Data of the generalized quadratic assignment problem.

The name of an instance has the numbers of departments and places, and how full the
places are in percent.

The files have the numbers of departments and places, the cost factor of the traffic
and the best known cost. Then come five tables: traffic between departments, distances
between places, cost of each department at each place, sizes of the departments and
space at the places.

The instance example is a small one that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from common.instances import locate

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    best_known: float
    traffic: np.ndarray  # cost for a distance of 1, for each pair of departments
    distance: np.ndarray
    cost: np.ndarray  # one row for each department, one column for each place
    size: np.ndarray  # of a department
    space: np.ndarray  # at a place


def load(name: str = "example") -> Data:
    path = HERE / "data" / "example.txt" if name == "example" else locate(HERE, name)
    numbers = np.array(path.read_text().split(), dtype=float)
    departments, places = numbers[:2].astype(int)
    shapes = [
        (departments, departments),
        (places, places),
        (departments, places),
        (departments,),
        (places,),
    ]
    ends = np.cumsum([int(np.prod(shape)) for shape in shapes])
    parts = np.split(numbers[4:], ends[:-1])
    traffic, distance, cost, size, space = (
        part.reshape(shape) for part, shape in zip(parts, shapes, strict=True)
    )
    return Data(numbers[3], numbers[2] * traffic, distance, cost, size, space)
