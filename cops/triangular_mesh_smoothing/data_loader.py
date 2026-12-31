"""Read the triangular meshes of COPS, which are Julia files.

A file has three tables: the coordinates of the points, the points at the corners of
each triangle, and the points that can't move. Rows of the first two tables start with
their number.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    position: np.ndarray  # coordinates of each point at the start
    corners: np.ndarray  # points at the corners of each triangle, counterclockwise
    fixed: np.ndarray  # points that can't move
    sides: pd.DataFrame  # triangle, point, point: from each corner to the next one
    min_area: float  # smallest area that a triangle can have


def load(name: str) -> Data:
    """Load a mesh by name, such as pacman."""
    return prepare(*read(instances.locate(HERE, name)))


def read(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return the positions, corners and fixed points, numbered from 0."""
    # The word before the name of a table tells what it is.
    tables = {}
    for kind, rows in re.findall(r"(\w+?)_\w+ = \[([^\]]*)\]", path.read_text()):
        numbers = [row.strip(" ,").split() for row in rows.strip().splitlines()]
        tables[kind] = np.array(numbers, dtype=float)
    corners = tables["TRIS" if "TRIS" in tables else "TETS"][:, 1:].astype(int) - 1
    return tables["xe"][:, 1:], corners, tables["Const"].ravel().astype(int) - 1


def prepare(position: np.ndarray, corners: np.ndarray, fixed: np.ndarray) -> Data:
    # Some points are not part of the mesh.
    used, numbers = np.unique(corners, return_inverse=True)
    position, fixed = position[used], np.flatnonzero(np.isin(used, fixed))
    corners = numbers.reshape(corners.shape)

    x, y = position[corners].transpose(2, 0, 1)
    following = np.roll(corners, -1, axis=1)
    area = (x * np.roll(y, -1, axis=1) - np.roll(x, -1, axis=1) * y).sum(axis=1) / 2
    # COPSBenchmark.jl uses this rule. It compares the area with the one of a triangle
    # whose sides have the length 1.
    unit = np.sqrt(3) / 4
    smallest = min(0.1 / len(used), 0.1 * area.min() / unit)
    return Data(
        position=position,
        corners=corners,
        fixed=fixed,
        sides=pd.DataFrame(
            {
                "triangle": np.repeat(np.arange(len(corners)), 3),
                "from": corners.ravel(),
                "to": following.ravel(),
            }
        ),
        min_area=smallest * unit,
    )
