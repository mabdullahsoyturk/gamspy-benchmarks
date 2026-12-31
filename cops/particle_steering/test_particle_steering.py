import math

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.particle_steering.data_loader import Data, load
from cops.particle_steering.gamspy_model import build_model

REPORT = "COPS 3.0, Table 9.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def find_shortest(data: Data) -> tuple[float, float]:
    """Return the exact shortest duration, and the tangent of the first angle.

    In the best flight, the tangent of the angle falls at a constant rate (see pages 59
    to 62 of "Applied Optimal Control" by Bryson and Ho). Here it falls from k to -k,
    because the vertical speed is 0 at both ends. The speed and height at the end then
    follow from integrals that have a formula.
    """

    def fly(k):
        duration = data.speed * k / (data.thrust * math.asinh(k))
        climb = (k * math.sqrt(1 + k**2) - math.asinh(k)) / (4 * k**2)
        return duration, data.thrust * duration**2 * climb

    low, high = 0.001, 1000.0
    for _ in range(100):
        middle = (low + high) / 2
        if fly(middle)[1] < data.height:
            low = middle
        else:
            high = middle
    return fly(low)[0], low


@pytest.mark.parametrize(
    "intervals", [150, pytest.param(200, marks=pytest.mark.full_license)]
)
def test_particle_steering(intervals):
    data = load(intervals)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal

    # This is a global optimum, up to the error of the trapezoidal rule.
    shortest, first = find_shortest(data)
    assert model.objective_value == pytest.approx(shortest, rel=1e-4)
    angle = model.container["angle"].toDense()
    law = np.arctan(np.linspace(first, -first, intervals + 1))
    assert angle == pytest.approx(law, abs=0.01)

    if intervals == 200:
        assert Published(0.554577, REPORT).matches(model.objective_value)
