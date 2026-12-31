import math
from itertools import combinations

import gamspy as gp
import pytest

from common.reference import Published
from cops.electrons_on_a_sphere.data_loader import load
from cops.electrons_on_a_sphere.gamspy_model import build_model

DATABASE = (
    "Cambridge Cluster Database, "
    "https://www-wales.ch.cam.ac.uk/~wales/CCD/Thomson/table.html"
)
REPORT = "COPS 3.0, Table 2.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def solve(electrons: int) -> float:
    """Solve the problem, check the solution and return the energy."""
    model = build_model(load(electrons))
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal

    # Compute the energy again from the coordinates.
    points = model.container["position"].toDense()
    assert len(points) == electrons
    for point in points:
        assert math.hypot(*point) == pytest.approx(1)
    energy = sum(1 / math.dist(a, b) for a, b in combinations(points, 2))
    assert energy == pytest.approx(model.objective_value)
    return model.objective_value


@pytest.mark.parametrize(
    ("electrons", "exact"),
    [
        (2, 1 / 2),  # opposite poles
        (3, 3 / math.sqrt(3)),  # triangle
        (4, 6 / math.sqrt(8 / 3)),  # tetrahedron
        (6, 12 / math.sqrt(2) + 3 / 2),  # octahedron
    ],
)
def test_known_shapes(electrons, exact):
    assert solve(electrons) == pytest.approx(exact)


@pytest.mark.parametrize(
    ("electrons", "value"),
    [(12, 49.1652530), (25, 243.8127602), (50, 1055.1823147), (100, 4448.3506343)],
)
def test_electrons_on_a_sphere(electrons, value):
    energy = solve(electrons)
    assert Published(value, DATABASE).matches(energy)
    # The energies of many local optima are close together, so also compare more digits.
    assert energy == pytest.approx(value, rel=1e-7)


def test_200_electrons():
    # The solver stops at a local optimum close to the best known one.
    energy = solve(200)
    assert Published(18438.9, REPORT).matches(energy)
    assert energy > 18438.8427
