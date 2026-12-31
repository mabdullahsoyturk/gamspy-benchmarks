from dataclasses import replace

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.triangular_mesh_smoothing.data_loader import Data, load, prepare
from cops.triangular_mesh_smoothing.gamspy_model import build_model

REPORT = "COPS 3.0, Table 18.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def solve(data: Data) -> tuple[float, np.ndarray]:
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    return model.objective_value, model.container["position"].toDense()


def measure(data: Data, position: np.ndarray) -> float:
    """Return the objective, computed with matrices as in the report."""
    # The columns are two sides of a triangle whose three sides have the length 1.
    ideal = np.array([[1, 1 / 2], [0, np.sqrt(3) / 2]])
    first, second, third = position[data.corners].transpose(1, 0, 2)
    sides = np.stack([second - first, third - first], axis=2)
    shape = sides @ np.linalg.inv(ideal)
    assert np.linalg.det(sides).min() >= 2 * data.min_area - 1e-9
    return ((shape**2).sum(axis=(1, 2)) / (2 * np.linalg.det(shape))).sum()


def make_mesh(size: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return a mesh of triangles with equal sides, in the shape of a rhombus."""
    row, column = np.divmod(np.arange((size + 1) ** 2), size + 1)
    position = np.column_stack([column + row / 2, row * np.sqrt(3) / 2])
    start = np.flatnonzero((row < size) & (column < size))
    up = np.column_stack([start, start + 1, start + size + 1])
    down = np.column_stack([start + 1, start + size + 2, start + size + 1])
    fixed = np.flatnonzero((row % size == 0) | (column % size == 0))
    return position, np.concatenate([up, down]), fixed


def test_load():
    data = load("pacman")
    # The file has 683 points, but the first one is not in any triangle.
    assert data.position.shape == (682, 2)
    assert data.corners.shape == (1182, 3)
    assert len(data.fixed) == 185
    assert data.position[0].tolist() == [0.8976, 0.2182]
    assert data.min_area == pytest.approx(3.12e-9, rel=1e-4, abs=0)


def test_perfect_mesh():
    # Move the inner points of a perfect mesh. The model has to move them back, because
    # 1 for each triangle is the best possible value.
    position, corners, fixed = make_mesh(8)
    inner = np.setdiff1d(np.arange(len(position)), fixed)
    moved = position.copy()
    random = np.random.default_rng(0)
    moved[inner] += random.uniform(-0.25, 0.25, (len(inner), 2))
    data = prepare(moved, corners, fixed)
    assert measure(data, moved) > 1.02 * len(corners)

    objective, found = solve(data)
    assert objective == pytest.approx(len(corners))
    assert found == pytest.approx(position, abs=1e-3)


def test_smallest_area():
    # Four triangles around one point that can move
    position = np.array([[0, 0], [4, 0], [3, 1], [0, 2], [1.5, 0.8]])
    corners = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
    data = prepare(position, corners, np.arange(4))
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    smallest = model.container["area"].toDense().min()

    # Don't allow the smallest triangle of the solution. All of them have to be larger
    # then, which makes the mesh worse.
    changed = replace(data, min_area=1.1 * smallest)
    objective, found = solve(changed)
    assert objective > model.objective_value + 0.01
    assert measure(changed, found) == pytest.approx(objective)


@pytest.mark.full_license
@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("pacman", 1250.45),
        pytest.param("deer", 2011.74, marks=pytest.mark.download),
        pytest.param("turtle", 4215.23, marks=pytest.mark.download),
    ],
)
def test_meshes(name, value):
    data = load(name)
    objective, position = solve(data)
    assert Published(value, REPORT).matches(objective)
    assert measure(data, position) == pytest.approx(objective)
    assert position[data.fixed] == pytest.approx(data.position[data.fixed])
