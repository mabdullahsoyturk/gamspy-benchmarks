import math

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.hanging_chain.data_loader import Data, load
from cops.hanging_chain.gamspy_model import build_model

REPORT = "COPS 3.0, Table 4.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def catenary(data: Data) -> tuple[float, float, float]:
    """Return scale, middle and shift of the exact shape of the chain.

    The shape is scale * cosh((position - middle) / scale) + shift.
    """
    rise = data.right - data.left
    target = math.sqrt(data.length**2 - rise**2)
    low, high = 0.01, 100.0
    for _ in range(100):
        scale = (low + high) / 2
        if 2 * scale * math.sinh(1 / (2 * scale)) > target:
            low = scale
        else:
            high = scale
    middle = 0.5 - scale * math.atanh(rise / data.length)
    return scale, middle, data.left - scale * math.cosh(middle / scale)


@pytest.mark.parametrize(
    ("intervals", "value"),
    [
        (200, 5.06891),
        (400, 5.06862),
        pytest.param(800, 5.06852, marks=pytest.mark.full_license),
    ],
)
def test_hanging_chain(intervals, value):
    data = load(intervals)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(value, REPORT).matches(model.objective_value)

    # The shape approaches the exact solution, a catenary, as intervals are added. The
    # difference is largest near the right end, as the README explains.
    height = model.container["height"].records["level"].to_numpy()
    scale, middle, shift = catenary(data)
    position = np.linspace(0, 1, intervals + 1)
    exact = scale * np.cosh((position - middle) / scale) + shift
    assert np.abs(height - exact).max() < 6 / intervals
