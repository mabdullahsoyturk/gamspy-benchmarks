"""Read the tetrahedral meshes of COPS, which have the format of the triangular ones."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances
from cops.triangular_mesh_smoothing.data_loader import read

HERE = Path(__file__).parent
# The faces of a tetrahedron with the corners 0 to 3. Seen from outside, the corners of
# each face are in counterclockwise order.
FACES = np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [0, 3, 2]])


@dataclass(frozen=True)
class Data:
    position: np.ndarray  # coordinates of each point at the start
    corners: np.ndarray  # points at the corners of each tetrahedron
    fixed: np.ndarray  # points that can't move
    edges: pd.DataFrame  # tetrahedron, point, point: all pairs of corners
    faces: pd.DataFrame  # tetrahedron, point, point, point
    min_volume: float  # smallest volume that a tetrahedron can have


def load(name: str) -> Data:
    """Load a mesh by name, such as gear."""
    return prepare(*read(instances.locate(HERE, name)))


def prepare(position: np.ndarray, corners: np.ndarray, fixed: np.ndarray) -> Data:
    first, *others = position[corners].transpose(1, 0, 2)
    volume = np.linalg.det(np.stack([other - first for other in others], axis=1)) / 6
    # COPSBenchmark.jl uses this rule. It compares the volume with the one of a
    # tetrahedron whose edges have the length 1.
    unit = np.sqrt(2) / 12
    smallest = min(0.1 / len(position), 0.1 * volume.min() / unit)
    return Data(
        position=position,
        corners=corners,
        fixed=fixed,
        edges=list_parts(corners, np.column_stack(np.triu_indices(4, 1))),
        faces=list_parts(corners, FACES),
        min_volume=smallest * unit,
    )


def list_parts(corners: np.ndarray, parts: np.ndarray) -> pd.DataFrame:
    """List the points of each part of each tetrahedron, such as its faces."""
    points = corners[:, parts].reshape(-1, parts.shape[1])
    table = pd.DataFrame(points)
    table.insert(0, "tetrahedron", np.repeat(np.arange(len(corners)), len(parts)))
    return table
