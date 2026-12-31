import math
from itertools import pairwise

import gamspy as gp
import numpy as np
import pytest

from common.reference import Bounded, Published
from cops.optimal_cam_shape.data_loader import Data, load
from cops.optimal_cam_shape.gamspy_model import build_model

REPORT = "COPS 3.0, Table 3.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def find_largest_radii(data: Data) -> list[float]:
    """Return an upper bound on the radius in directions -1 to n + 2."""
    n = data.directions
    angle = 2 * math.pi / 5 / (n + 1)
    # A straight line that touches the round part. A cam without dents stays inside it.
    # For the inverse radius, the rule for "no dent" is linear.
    inverse = [1 / data.smallest, 1 / data.smallest]
    for _ in range(n):
        inverse.append(2 * math.cos(angle) * inverse[-1] - inverse[-2])
    radii = [data.smallest, data.smallest]
    for value in inverse[2:]:
        line = 1 / value if value > 0 else math.inf
        radii.append(min(line, radii[-1] + data.slope * angle, data.largest))
    return [*radii, data.largest, radii[-1]]


def check_cam(data: Data, radii: list[float]) -> None:
    angle = 2 * math.pi / 5 / (data.directions + 1)
    # The round part comes first. The last direction is on the other side of the tip.
    assert radii[:2] == pytest.approx([data.smallest] * 2)
    assert radii[-2:] == pytest.approx([data.largest, radii[-3]])
    assert min(radii) > data.smallest - 1e-6
    assert max(radii) < data.largest + 1e-6
    for before, after in pairwise(radii):
        assert abs(after - before) < data.slope * angle + 1e-6
    # Three neighbors have no dent if the triangle of the outer two and the center is
    # not larger than the two triangles on both sides of the middle one.
    for a, b, c in zip(radii[:-2], radii[1:-1], radii[2:], strict=True):
        small = (a * b + b * c) * math.sin(angle) / 2
        assert a * c * math.sin(2 * angle) / 2 < small + 1e-6


@pytest.mark.parametrize(
    ("directions", "value"),
    [
        (300, None),
        pytest.param(800, 4.27427, marks=pytest.mark.full_license),
        pytest.param(1000, 4.27399, marks=pytest.mark.full_license),
        pytest.param(1200, 4.27380, marks=pytest.mark.full_license),
    ],
)
def test_optimal_cam_shape(directions, value):
    data = load(directions)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    if value:
        assert Published(value, REPORT).matches(model.objective_value)

    radii = model.container["radius"].toDense().tolist()
    check_cam(data, radii)
    opening = math.pi * data.valve**2 * np.mean(radii[2:-2])
    assert opening == pytest.approx(model.objective_value)

    # The cam with the largest radii follows the rules too, so it is the best one.
    best = find_largest_radii(data)
    check_cam(data, best)
    exact = math.pi * data.valve**2 * np.mean(best[2:-2])
    assert Bounded(exact, exact, "see the README").matches(model.objective_value)
    assert model.objective_value == pytest.approx(exact, rel=1e-6)
