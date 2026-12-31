"""Data of the journal bearing problem.

COPS has no instance files. It defines one bearing, and an instance is the number of
grid points inside the film of oil, around the shaft and along it.
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Data:
    around: int
    along: int
    width: float  # distance of two grid points around the shaft
    height: float  # distance of two grid points along the shaft
    push: np.ndarray  # how much the pressure at a point around the shaft is wanted
    weight_around: np.ndarray  # weight of the slope from a point to the next one around
    weight_along: np.ndarray  # weight of the slopes along the shaft at a point around


def load(
    around: str | int,
    along: str | int,
    eccentricity: float = 0.1,
    length: float = 20,
) -> Data:
    """Load the problem for a grid, such as 50 points around and 100 points along."""
    around, along = int(around), int(along)
    angle = np.linspace(0, 2 * np.pi, around + 2)
    # The film of oil is thin on one side of the shaft and thick on the other side.
    thickness = (1 + eccentricity * np.cos(angle)) ** 3
    before, after = np.roll(thickness, 1), np.roll(thickness, -1)
    return Data(
        around=around,
        along=along,
        width=2 * np.pi / (around + 1),
        height=length / (along + 1),
        push=eccentricity * np.sin(angle),
        # A triangle has the average thickness of its corners. Each line belongs to two
        # triangles, and its weight is the average of both.
        weight_around=(thickness + after) / 2,
        weight_along=(before + 4 * thickness + after) / 6,
    )
