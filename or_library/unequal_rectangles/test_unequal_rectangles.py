import math
from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Proven
from or_library.unequal_rectangles.data_loader import load
from or_library.unequal_rectangles.gamspy_model import build_model, get_centers

OWN_SOLVE = "solved to optimality with CPLEX"
# CPLEX accepts solutions that break a constraint by this much.
TOLERANCE = 1e-5


def test_parser():
    data = load("rect1-3")
    assert data.radius == 4.18
    assert data.rectangles.iloc[0].tolist() == [1, 1.10, 1.61]
    assert data.rectangles.iloc[-1].tolist() == [10, 3.79, 4.79]


def test_squares():
    data = load("square1-1")
    assert data.radius == 3.44
    assert len(data.rectangles) == 10
    assert (data.rectangles["length"] == data.rectangles["width"]).all()


@pytest.mark.parametrize("name", ["rect1", "rect1-0", "rect1-4"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="rect1-1, rect1-2 or rect1-3"):
        load(name)


@pytest.mark.parametrize(
    ("name", "best"),
    [
        ("rect1-1", 18.4441),
        ("rect1-2", 28.9390),
        ("rect1-3", 39.4588),
        ("square1-1", 23.9878),
        ("square1-2", 37.7471),
        ("square1-3", 52.7555),
    ],
)
def test_unequal_rectangles(name, best):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Proven(best, OWN_SOLVE)
    assert reference.matches(model.objective_value)

    # Check the packing in plain Python.
    sizes = data.rectangles.set_index("rectangle")
    packed = [
        (x, y, sizes.loc[rectangle, "length"], sizes.loc[rectangle, "width"])
        for rectangle, (x, y) in get_centers(model).items()
    ]
    assert reference.matches(sum(length * width for _, _, length, width in packed))
    for x, y, length, width in packed:
        corner = math.hypot(abs(x) + length / 2, abs(y) + width / 2)
        assert corner <= data.radius + TOLERANCE
    for (x1, y1, length1, width1), (x2, y2, length2, width2) in combinations(packed, 2):
        gap_x = abs(x1 - x2) - (length1 + length2) / 2
        gap_y = abs(y1 - y2) - (width1 + width2) / 2
        assert max(gap_x, gap_y) >= -TOLERANCE
