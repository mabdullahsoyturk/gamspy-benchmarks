import math
from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Published
from or_library.unequal_circles.data_loader import Data, load
from or_library.unequal_circles.gamspy_model import build_model, get_centers

MASUDA = (
    "López and Beasley, as listed in Masuda et al., Table 1, "
    "https://www.kurims.kyoto-u.ac.jp/~kyodo/kokyuroku/contents/pdf/2108-06.pdf"
)
REFERENCES = [
    ("circle1-1", Published(83.080, MASUDA)),
    ("circle1-2", Published(124.620, MASUDA)),
]
# Solvers accept solutions that break a constraint by a small amount.
TOLERANCE = 1e-4


def check_packing(model: gp.Model, data: Data) -> float:
    """Check the packing without GAMSPy, and return its area."""
    radii = data.circles.set_index("circle")["radius"]
    packed = [(x, y, radii[circle]) for circle, (x, y) in get_centers(model).items()]
    for x, y, radius in packed:
        assert math.hypot(x, y) + radius <= data.container_radius + TOLERANCE
    for (x1, y1, radius1), (x2, y2, radius2) in combinations(packed, 2):
        assert math.hypot(x1 - x2, y1 - y2) >= radius1 + radius2 - TOLERANCE
    return sum(math.pi * radius**2 for _, _, radius in packed)


def test_parser():
    data = load("circle1-3")
    assert data.container_radius == 9.31
    assert len(data.circles) == 10
    assert data.circles.iloc[0].tolist() == [1, 1.08]
    assert data.circles.iloc[-1].tolist() == [10, 4.72]


@pytest.mark.parametrize("name", ["circle1", "circle1-0", "circle1-4"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="circle1-1, circle1-2 or circle1-3"):
        load(name)


@pytest.mark.parametrize(("name", "reference"), REFERENCES)
def test_local_solver(name, reference):
    # SBB finds the best packings here, but can't prove that they are optimal.
    data = load(name)
    model = build_model(data)
    model.solve(solver="SBB")
    assert model.status in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalLocal)
    assert reference.matches(model.objective_value)
    assert reference.matches(check_packing(model, data))


@pytest.mark.global_solver
@pytest.mark.parametrize("solver", ["BARON", "SCIP"])
@pytest.mark.parametrize(("name", "reference"), REFERENCES)
def test_unequal_circles(name, reference, solver):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(solver=solver, options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert reference.matches(model.objective_value)
    assert reference.matches(check_packing(model, data))
