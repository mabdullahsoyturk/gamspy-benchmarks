import math
from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Bounded, Published
from cops.largest_small_polygon.data_loader import load
from cops.largest_small_polygon.gamspy_model import build_model, get_corners

PAPER = "Bingane (2023), Table 1 and Theorem 1, https://arxiv.org/abs/2009.07893v3"
REPORT = "COPS 3.0, Table 1.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def largest_possible_area(sides: int) -> float:
    """Upper bound on the area. With an odd number of sides, it is the exact optimum."""
    return sides / 2 * (math.sin(math.pi / sides) - math.tan(math.pi / (2 * sides)))


REFERENCES = {
    6: Published(0.674981, PAPER),
    8: Published(0.726868, PAPER),
    9: Published(largest_possible_area(9), PAPER),
    10: Published(0.749137, PAPER),
    12: Published(0.760730, PAPER),
    # Solvers often stop at a poor local optimum. The lower bounds are the best areas
    # that any solver found in the COPS report.
    50: Bounded(0.784015, largest_possible_area(50), f"{REPORT}; {PAPER}"),
    100: Bounded(0.785023, largest_possible_area(100), f"{REPORT}; {PAPER}"),
}


@pytest.mark.parametrize(
    "sides",
    [
        *(6, 8, 9, 10, 12),
        pytest.param(50, marks=pytest.mark.full_license),
        pytest.param(100, marks=pytest.mark.full_license),
    ],
)
def test_largest_small_polygon(sides):
    model = build_model(load(sides))
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    reference = REFERENCES[sides]
    assert reference.matches(model.objective_value)
    if isinstance(reference, Bounded):
        # The bounds are so close together that the usual tolerance is too generous.
        assert model.objective_value >= reference.lower

    # Check the diameter and area again from the coordinates of the corners.
    corners = get_corners(model)
    assert len(corners) == sides
    assert max(math.dist(a, b) for a, b in combinations(corners, 2)) < 1 + 1e-6
    next_corners = corners[1:] + corners[:1]
    area = sum(
        x1 * y2 - x2 * y1
        for (x1, y1), (x2, y2) in zip(corners, next_corners, strict=True)
    )
    assert area / 2 == pytest.approx(model.objective_value)
