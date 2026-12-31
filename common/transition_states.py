"""Meshes, energies and mountain passes for the COPS transition state problems.

The three problems, Lane-Emden, Dirichlet and Henon, look for a function u that is zero
on the boundary of an area, and whose energy is the integral of

    a/2 * |gradient of u|^2 + b/2 * u^2 - c/4 * u^4.

The energy is 0 for u = 0. In every direction from there, it first rises and then falls
below 0. A transition state, or mountain pass, is the lowest point of the ridge.

A mesh divides the area into triangles. The function is described by its values at the
nodes of the mesh, and it is linear in each triangle.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

MESHES = Path(__file__).parent / "cops_meshes"


@dataclass(frozen=True)
class Mesh:
    points: np.ndarray  # x and y of each node
    triangles: np.ndarray  # the three nodes of each triangle, starting at 0
    boundary: np.ndarray  # True for nodes on the boundary
    bump: np.ndarray  # a function from 0 on the boundary to 1 at its highest point


@dataclass(frozen=True)
class Energy:
    """The energy 1/2 * sum(K_ij u_i u_j) - 1/4 * sum(w_i u_i^4) of a function u.

    Only the nodes that are not on the boundary are included, since u is 0 on it.
    """

    stiffness: pd.DataFrame  # K, with a row and a column for each node
    weight: pd.Series  # w, for each node

    def value(self, u: np.ndarray) -> float:
        return u @ self.stiffness.to_numpy() @ u / 2 - self.weight @ u**4 / 4


def load_mesh(name: str) -> Mesh:
    """Load one of the meshes rectangle, circle and circle_rec.

    The last one is a circle with a square cut out of its center.
    """
    text = instances.locate(MESHES, name).read_text(encoding="utf-8")
    tables = {
        key: np.array(
            [
                line.split()
                for line in body.replace(";", "\n").split("\n")
                if line.strip()
            ],
            float,
        )
        for key, body in re.findall(r"(\w+) = (?:Float64)?\[(.*?)\]", text, re.DOTALL)
    }
    return Mesh(
        points=tables["COORDS"],
        triangles=tables["TRIANG"].astype(int) - 1,
        boundary=tables["BNDRY"].ravel() == 1,
        bump=tables["UE"].ravel(),
    )


def make_energy(mesh: Mesh, a: float, b: float, c: np.ndarray | float) -> Energy:
    """Return the energy for numbers a and b, and a c that can differ between nodes."""
    count = len(mesh.points)
    corners = mesh.points[mesh.triangles]
    # In each triangle, the side opposite to each corner
    sides = np.roll(corners, 1, axis=1) - np.roll(corners, -1, axis=1)
    areas = (sides[:, 0, 0] * sides[:, 1, 1] - sides[:, 0, 1] * sides[:, 1, 0]) / 2

    # Each node gets a third of the area of every triangle around it.
    share = np.zeros(count)
    stiffness = np.zeros((count, count))
    for i in range(3):
        np.add.at(share, mesh.triangles[:, i], areas / 3)
        for j in range(3):
            product = (sides[:, i] * sides[:, j]).sum(axis=1)
            nodes = mesh.triangles[:, i], mesh.triangles[:, j]
            np.add.at(stiffness, nodes, a * product / (4 * areas))
    stiffness += np.diag(b * share)

    inside = np.flatnonzero(~mesh.boundary)
    return Energy(
        stiffness=pd.DataFrame(stiffness).loc[inside, inside],
        weight=pd.Series(c * share).loc[inside],
    )


def find_end(mesh: Mesh, energy: Energy) -> np.ndarray:
    """Return the function at which the path across the ridge ends.

    As in COPS, the path starts at u = 0 and ends at a multiple of the bump that comes
    with the mesh. It is the multiple for which the energy has fallen to 0 again.
    """
    u = mesh.bump[~mesh.boundary]
    return u * np.sqrt(2 * (u @ energy.stiffness @ u) / (energy.weight @ u**4))


def find_mountain_pass(energy: Energy) -> tuple[float, np.ndarray]:
    """Return the energy of the mountain pass and its function.

    For any function u, the energy of t * u rises with t up to a highest point, and
    then falls. The mountain pass is the lowest of these highest points. Replacing u by
    the solution v of K v = w * u^3 never makes the highest point higher, so repeat this
    until nothing changes. The result can depend on the start, so start once from each
    node. This finds the lowest energy that we know, but doesn't prove that no lower one
    exists.
    """
    stiffness = energy.stiffness.to_numpy()
    weight = energy.weight.to_numpy()[:, None]
    inverse = np.linalg.inv(stiffness)

    u = inverse / inverse.max(axis=0)  # one start in each column
    change = np.inf
    while change > 1e-9:
        new = inverse @ (weight * u**3)
        new /= new.max(axis=0)
        change = np.abs(new - u).max()
        u = new

    square = (u * (stiffness @ u)).sum(axis=0)
    fourth = (weight * u**4).sum(axis=0)
    values = square**2 / (4 * fourth)
    best = values.argmin()
    return values[best], u[:, best] * np.sqrt(square[best] / fourth[best])
