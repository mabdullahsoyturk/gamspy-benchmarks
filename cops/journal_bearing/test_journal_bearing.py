from dataclasses import replace

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.journal_bearing.data_loader import Data, load
from cops.journal_bearing.gamspy_model import build_model

REPORT = "COPS 3.0, Table 16.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"
CUTEST = "JNLBRNG1 in CUTEst, https://bitbucket.org/optrove/sif"


def solve(data: Data) -> tuple[float, np.ndarray]:
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    return model.objective_value, model.container["pressure"].toDense()


def sum_triangles(around: int, along: int, pressure: np.ndarray) -> float:
    """Return the objective as the report defines it: an integral over triangles."""
    angle = np.linspace(0, 2 * np.pi, around + 2)[:, None]
    width, height = 2 * np.pi / (around + 1), 20 / (along + 1)
    thickness = np.broadcast_to((1 + 0.1 * np.cos(angle)) ** 3, pressure.shape)

    def corners(table):
        lower = table[:-1, :-1], table[1:, :-1], table[:-1, 1:]
        upper = table[1:, 1:], table[:-1, 1:], table[1:, :-1]
        return lower, upper

    total = -(0.1 * np.sin(angle) * pressure).sum() * width * height
    # The first corner is the one with the right angle.
    for (corner, a, b), weights in zip(
        corners(pressure), corners(thickness), strict=True
    ):
        slopes = ((a - corner) / width) ** 2 + ((b - corner) / height) ** 2
        total += (sum(weights) / 3 * slopes / 2).sum() * width * height / 2
    return total


@pytest.mark.parametrize(
    ("around", "along", "value"),
    [
        (21, 21, -0.18005),
        pytest.param(73, 73, -0.18055, marks=pytest.mark.full_license),
        pytest.param(98, 98, -0.18057, marks=pytest.mark.full_license),
    ],
)
def test_journal_bearing(around, along, value):
    # The names in CUTEst count the points on the boundary too: 23, 75 and 100.
    objective, pressure = solve(load(around, along))
    assert Published(value, CUTEST).matches(objective)
    assert pressure.min() >= 0
    assert sum_triangles(around, along, pressure) == pytest.approx(objective)


@pytest.mark.full_license
@pytest.mark.parametrize(
    ("along", "value"), [(50, -0.154824), (75, -0.154984), (100, -0.155042)]
)
def test_values_in_report(along, value):
    # The values in the report come from other weights. The COPS model multiplies the
    # wrong corners by 2, so that the weights of half of the triangles add up to 4
    # instead of 3. With these weights, the model gives the values in the report.
    data = load(50, along)
    thickness = (1 + 0.1 * np.cos(np.linspace(0, 2 * np.pi, 52))) ** 3
    before, after = np.roll(thickness, 1), np.roll(thickness, -1)
    data = replace(
        data,
        weight_around=(3 * thickness + 4 * after) / 6,
        weight_along=(2 * before + 3 * thickness + 2 * after) / 6,
    )
    objective, _ = solve(data)
    assert Published(value, REPORT).matches(objective)


def test_no_better_solution():
    # The problem is convex and smooth, and each value only has its own bounds. So a
    # solution is a global optimum if changing any single value doesn't make it better.
    objective, pressure = solve(load(21, 21))
    for change in (-0.0001, 0.0001):
        for point in np.ndindex(21, 21):
            inside = point[0] + 1, point[1] + 1
            changed = pressure.copy()
            changed[inside] = max(pressure[inside] + change, 0)
            assert sum_triangles(21, 21, changed) >= objective - 1e-9
