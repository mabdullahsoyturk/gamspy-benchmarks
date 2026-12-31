"""Data of the electrons on a sphere problem.

COPS has no instance files. An instance is the number of electrons.
"""

import math
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    start: pd.DataFrame  # electron, axis, position: where the solver starts


def load(electrons: int | str) -> Data:
    """Return the problem for this number of electrons.

    The solver starts from points on a spiral from pole to pole. Each step
    down has the same height and turns by the golden angle, which spreads the points
    evenly.
    """
    count = int(electrons)
    golden_angle = math.pi * (3 - math.sqrt(5))
    start = []
    for electron in range(1, count + 1):
        z = 1 - (2 * electron - 1) / count
        radius = math.sqrt(1 - z**2)
        angle = golden_angle * electron
        position = {
            "x": radius * math.cos(angle),
            "y": radius * math.sin(angle),
            "z": z,
        }
        start += [(electron, axis, value) for axis, value in position.items()]
    return Data(start=pd.DataFrame(start, columns=["electron", "axis", "position"]))
