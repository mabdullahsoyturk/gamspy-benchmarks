import math

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from cops.minimal_surface_with_obstacle.data_loader import load
from cops.minimal_surface_with_obstacle.gamspy_model import build_model

REPORT = "COPS 3.0, Table 17.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def solve(across: int, up: int) -> tuple[float, np.ndarray]:
    model = build_model(load(across, up))
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    return model.objective_value, model.container["surface"].toDense()


def measure_area(surface: np.ndarray) -> float:
    """Return the area of all triangles, from the cross products of their sides."""
    x, y = np.meshgrid(*(np.linspace(0, 1, n) for n in surface.shape), indexing="ij")
    point = np.stack([x, y, surface], axis=-1)
    a, b, c, d = point[:-1, :-1], point[1:, :-1], point[:-1, 1:], point[1:, 1:]
    doubled = np.linalg.norm(np.cross(b - a, c - a), axis=-1)
    doubled += np.linalg.norm(np.cross(b - d, c - d), axis=-1)
    return doubled.sum() / 2


def test_obstacle():
    # With 6 points inside, the block from 1/4 to 3/4 goes from 1.75 to 5.25.
    data = load(6, 7)
    assert data.obstacle[:, 4].tolist() == [0, 1, 1, 1, 1, 1, 1, 0]
    # With 7 points inside, it goes exactly from 2 to 6.
    assert data.obstacle[3, :].tolist() == [0, 0, 1, 1, 1, 1, 1, 0, 0]


@pytest.mark.full_license
@pytest.mark.parametrize(
    ("up", "value"), [(50, 2.51488), (75, 2.50568), (100, 2.50694)]
)
def test_minimal_surface(up, value):
    objective, surface = solve(50, up)
    assert Published(value, REPORT).matches(objective)
    assert measure_area(surface) == pytest.approx(objective)


def test_no_better_solution():
    # The problem is convex and smooth, and each height only has its own bounds. So a
    # solution is a global optimum if changing any single height doesn't make it better.
    objective, surface = solve(25, 25)
    assert Proven(2.52889, "The check at the end of this test").matches(objective)
    assert measure_area(surface) == pytest.approx(objective)

    x = np.linspace(0, 1, 27)
    for end in (0, 26):
        assert surface[:, end] == pytest.approx(1 - (2 * x - 1) ** 2)
        assert surface[end, :] == pytest.approx(0)
    block = slice(math.floor(26 / 4), math.ceil(26 * 3 / 4) + 1)
    obstacle = np.zeros((27, 27))
    obstacle[block, block] = 1
    assert np.all(surface >= obstacle - 1e-9)

    for change in (-0.0001, 0.0001):
        for point in np.ndindex(25, 25):
            inside = point[0] + 1, point[1] + 1
            changed = surface.copy()
            changed[inside] = max(surface[inside] + change, obstacle[inside])
            assert measure_area(changed) >= objective - 1e-9
