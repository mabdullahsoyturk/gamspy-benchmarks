from itertools import combinations
from math import dist, exp

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.molecular_clusters.gamspy_model import build_model, solve

DATABASE = "Cambridge Energy Landscape Database"
# Number of atoms, energy, and value
CLUSTERS = [
    (2, "lennard-jones", -1),
    (3, "lennard-jones", -3),
    (4, "lennard-jones", -6),
    (7, "lennard-jones", -16.505384),
    (10, "lennard-jones", -28.422532),
    (7, "morse", -17.552961),
    (10, "morse", -31.888630),
]


@pytest.mark.parametrize(("atoms", "energy", "reference"), CLUSTERS)
def test_molecular_clusters(atoms: int, energy: str, reference: float):
    model = build_model(atoms, energy)
    # Small clusters need fewer starts.
    solve(model, tries=100 if atoms == 10 else 20)
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(reference, DATABASE).matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, abs=1e-6)

    places = model.container["place"].toDense()
    assert abs(places).max() <= 5
    total = 0
    for first, second in combinations(places, 2):
        distance = dist(first, second)
        if energy == "lennard-jones":
            total += distance**-12 - 2 * distance**-6
        else:
            total += (1 - exp(3 * (1 - distance))) ** 2 - 1
    assert total == pytest.approx(model.objective_value, abs=1e-6)
