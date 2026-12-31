import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from common.transition_states import (
    Mesh,
    find_end,
    find_mountain_pass,
    make_energy,
)
from cops.lane_emden_transition_states.data_loader import Data, load, prepare
from cops.lane_emden_transition_states.gamspy_model import build_model

REPORT = "COPS 3.0, Table 20.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def solve(data: Data) -> float:
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal

    path = model.container["value"].toDense()
    assert path.shape == (data.points + 2, len(data.energy.weight))
    assert np.all(path[0] == 0)
    assert path[-1] == pytest.approx(data.start[-1])
    steps = np.linalg.norm(np.diff(path, axis=0), axis=1)
    assert steps.max() <= data.max_step * (1 + 1e-6)
    highest = max(data.energy.value(u) for u in path)
    assert highest == pytest.approx(model.objective_value, rel=1e-6)
    return model.objective_value


def make_mesh(size: int) -> Mesh:
    """Return a mesh of the unit square, with two triangles in each small square."""
    row, column = np.divmod(np.arange((size + 1) ** 2), size + 1)
    x, y = column / size, row / size
    start = np.flatnonzero((row < size) & (column < size))
    right, up = start + 1, start + size + 1
    return Mesh(
        points=np.column_stack([x, y]),
        triangles=np.concatenate(
            [
                np.column_stack([start, right, up]),
                np.column_stack([up + 1, up, right]),
            ]
        ),
        boundary=(row % size == 0) | (column % size == 0),
        bump=16 * x * (1 - x) * y * (1 - y),
    )


def test_small_mesh():
    mesh = make_mesh(5)
    energy = make_energy(mesh, a=1, b=0, c=1)
    end = find_end(mesh, energy)
    lowest, _ = find_mountain_pass(energy)
    # With more points, the path can't step over as much of the ridge, so its highest
    # point gets closer to the mountain pass.
    highest = [solve(prepare(energy, end, points)) for points in (5, 10, 20, 40)]
    assert highest == sorted(highest)
    assert 0.98 * lowest < highest[-1] < lowest


@pytest.mark.full_license
@pytest.mark.parametrize(("points", "value"), [(10, 8.49464), (20, 9.11000)])
def test_lane_emden(points, value):
    data = load(points)
    highest = solve(data)
    assert Published(value, REPORT).matches(highest)
    lowest, _ = find_mountain_pass(data.energy)
    assert highest < lowest
