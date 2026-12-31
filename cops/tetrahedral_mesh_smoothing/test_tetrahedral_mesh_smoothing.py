from dataclasses import replace
from itertools import permutations

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.tetrahedral_mesh_smoothing.data_loader import Data, load, prepare
from cops.tetrahedral_mesh_smoothing.gamspy_model import build_model

REPORT = "COPS 3.0, Table 19.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def solve(data: Data) -> tuple[float, np.ndarray]:
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    return model.objective_value, model.container["position"].toDense()


def measure(data: Data, position: np.ndarray) -> float:
    """Return the objective, computed with matrices as in the report."""
    # The columns are three edges of a tetrahedron whose six edges have the length 1.
    ideal = np.array(
        [
            [1, 1 / 2, 1 / 2],
            [0, np.sqrt(3) / 2, np.sqrt(3) / 6],
            [0, 0, np.sqrt(2 / 3)],
        ]
    )
    first, *others = position[data.corners].transpose(1, 0, 2)
    edges = np.stack([other - first for other in others], axis=2)
    shape = edges @ np.linalg.inv(ideal)
    assert np.linalg.det(edges).min() >= 6 * data.min_volume - 1e-9
    size = 3 * np.linalg.det(shape) ** (2 / 3)
    return ((shape**2).sum(axis=(1, 2)) / size).sum()


def make_mesh(size: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return a mesh of a cube, with six tetrahedra in each of its small cubes."""
    shape = (size + 1, size + 1, size + 1)
    position = np.stack(np.unravel_index(np.arange((size + 1) ** 3), shape), axis=1)
    corners = []
    for start in np.ndindex(size, size, size):
        # Each tetrahedron goes from one corner of a small cube to the opposite one, and
        # takes one step along each axis.
        for order in permutations(range(3)):
            path = [np.array(start)]
            for axis in order:
                path.append(path[-1] + np.eye(3, dtype=int)[axis])
            points = np.ravel_multi_index(np.transpose(path), shape)
            is_turned = np.linalg.det(np.eye(3)[list(order)]) < 0
            corners.append(points[[0, 2, 1, 3]] if is_turned else points)
    fixed = np.flatnonzero(((position == 0) | (position == size)).any(axis=1))
    return position.astype(float), np.array(corners), fixed


def test_load():
    data = load("gear")
    assert data.position.shape == (866, 3)
    assert data.corners.shape == (3116, 4)
    assert len(data.fixed) == 606
    assert data.position[0].tolist() == [-1.29203, -1.27247, -0.2944]
    # A tetrahedron has six edges and four faces.
    assert len(data.edges) == 6 * 3116
    assert len(data.faces) == 4 * 3116
    assert data.min_volume == pytest.approx(9.896064606e-6, rel=1e-4, abs=0)


def test_small_mesh():
    # Move the inner points of a regular mesh of a cube.
    position, corners, fixed = make_mesh(3)
    inner = np.setdiff1d(np.arange(len(position)), fixed)
    moved = position.copy()
    random = np.random.default_rng(0)
    moved[inner] += random.uniform(-0.25, 0.25, (len(inner), 3))
    data = prepare(moved, corners, fixed)
    objective, found = solve(data)
    assert objective == pytest.approx(measure(data, found))
    assert objective <= measure(data, position) + 1e-6

    # The solution is a local optimum: moving any inner point a little makes it worse.
    for point in inner:
        for step in (*np.eye(3), *-np.eye(3)):
            changed = found.copy()
            changed[point] += 0.001 * step
            assert measure(data, changed) > objective


def test_smallest_volume():
    # Four tetrahedra around one point that can move
    position = np.array([[0, 0, 0], [3, 0, 0], [0, 2, 0], [0, 0, 1], [0.5, 0.4, 0.25]])
    corners = np.array([[4, 1, 2, 3], [0, 4, 2, 3], [0, 1, 4, 3], [0, 1, 2, 4]])
    data = prepare(position, corners, np.arange(4))
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    smallest = model.container["volume"].toDense().min()

    # Don't allow the smallest tetrahedron of the solution. All of them have to be
    # larger then, which makes the mesh worse.
    changed = replace(data, min_volume=1.1 * smallest)
    objective, found = solve(changed)
    assert objective > model.objective_value + 0.01
    assert measure(changed, found) == pytest.approx(objective)


@pytest.mark.full_license
@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("gear", 4151.63),
        pytest.param("duct20", 4826.85, marks=pytest.mark.download),
        pytest.param("hook", 6057.35, marks=pytest.mark.download),
        pytest.param("foam5", 6425.60, marks=pytest.mark.download),
        pytest.param("duct15", 10495.1, marks=pytest.mark.download),
    ],
)
def test_meshes(name, value):
    data = load(name)
    objective, position = solve(data)
    assert Published(value, REPORT).matches(objective)
    assert measure(data, position) == pytest.approx(objective)
    assert position[data.fixed] == pytest.approx(data.position[data.fixed])
