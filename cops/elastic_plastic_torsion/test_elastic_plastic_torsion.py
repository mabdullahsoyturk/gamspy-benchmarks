import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.elastic_plastic_torsion.data_loader import Data, load
from cops.elastic_plastic_torsion.gamspy_model import build_model

REPORT = "COPS 3.0, Table 15.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"
CUTEST = "TORSIONA in CUTEst, https://bitbucket.org/optrove/sif"


def sum_triangles(data: Data, stress: np.ndarray) -> float:
    """Return the objective as the report defines it: an integral over triangles."""
    width, height = 1 / (data.across + 1), 1 / (data.up + 1)
    lower = stress[:-1, :-1], stress[1:, :-1], stress[:-1, 1:]
    upper = stress[1:, 1:], stress[:-1, 1:], stress[1:, :-1]
    total = 0
    # The first corner is the one with the right angle.
    for corner, across, up in (lower, upper):
        slopes = ((across - corner) / width) ** 2 + ((up - corner) / height) ** 2
        average = (corner + across + up) / 3
        total += (slopes / 2 - data.twist * average).sum() * width * height / 2
    return total


@pytest.mark.parametrize(
    ("across", "up", "reference"),
    [
        (20, 20, Published(-0.41611, CUTEST)),
        pytest.param(
            50, 50, Published(-0.418087, REPORT), marks=pytest.mark.full_license
        ),
        pytest.param(
            50, 100, Published(-0.418239, REPORT), marks=pytest.mark.full_license
        ),
    ],
)
def test_elastic_plastic_torsion(across, up, reference):
    data = load(across, up)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert reference.matches(model.objective_value)

    # The stress potential is never larger than the distance to the boundary.
    stress = model.container["stress"].toDense()
    x = np.linspace(0, 1, across + 2)[:, None]
    y = np.linspace(0, 1, up + 2)[None, :]
    limit = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    assert np.all(np.abs(stress) <= limit + 1e-9)
    assert sum_triangles(data, stress) == pytest.approx(model.objective_value)


def test_no_better_solution():
    # The problem is convex and smooth, and each value only has its own bounds. So a
    # solution is a global optimum if changing any single value doesn't make it better.
    data = load(20, 20)
    model = build_model(data)
    model.solve()
    stress = model.container["stress"].toDense()
    limit = model.container["distance"].toDense()
    assert np.all(model.container["stress"].records["lower"] == -limit.ravel())
    best = sum_triangles(data, stress)
    for change in (-0.0001, 0.0001):
        for point in np.ndindex(stress.shape):
            changed = stress.copy()
            changed[point] = np.clip(
                stress[point] + change, -limit[point], limit[point]
            )
            assert sum_triangles(data, changed) >= best - 1e-9
