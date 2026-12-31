"""Data of the minimal surface problem with an obstacle.

COPS has no instance files. It defines one frame and one obstacle, and an instance is
the number of grid points inside the frame, across and up.
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Data:
    across: int
    up: int
    frame: np.ndarray  # height of the frame at both ends, at each point across
    obstacle: np.ndarray  # height of the obstacle at each point


def load(across: str | int, up: str | int) -> Data:
    """Load the problem for a grid, such as 50 points across and 100 points up."""
    across, up = int(across), int(up)
    x = np.linspace(0, 1, across + 2)
    # The obstacle is a block of height 1 in the middle.
    obstacle = np.outer(covered(across), covered(up)).astype(float)
    return Data(across=across, up=up, frame=1 - (2 * x - 1) ** 2, obstacle=obstacle)


def covered(inside: int) -> np.ndarray:
    """Return which points in one direction are over the block, from 1/4 to 3/4.

    If the block ends between two points, both count. Otherwise, the surface would cut
    through the edge of the block.
    """
    point = np.arange(inside + 2)
    last = inside + 1
    # This compares whole numbers, so there are no rounding errors.
    return (4 * (point + 1) > last) & (4 * (point - 1) < 3 * last)
