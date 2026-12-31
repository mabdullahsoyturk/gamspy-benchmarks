from itertools import pairwise

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.hang_glider.data_loader import Data, load
from cops.hang_glider.gamspy_model import build_model

REPORT = "COPS 3.0, Table 11.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def fly(data: Data, duration: float, lift: np.ndarray) -> np.ndarray:
    """Follow the flight with the Runge-Kutta method, using the forces of the report.

    Returns the distance, height, forward speed and upward speed at the end.
    """

    def derive(state, coefficient):
        x, _, forward, upward = state
        r = (x / data.radius - 2.5) ** 2
        w = upward - data.updraft * (1 - r) * np.exp(-r)
        v = np.hypot(forward, w)
        sine, cosine = w / v, forward / v
        pressure = data.air * data.wing * v**2 / 2
        lifting = coefficient * pressure
        dragging = (data.drag + data.lift_drag * coefficient**2) * pressure
        return np.array(
            [
                forward,
                upward,
                (-lifting * sine - dragging * cosine) / data.mass,
                (lifting * cosine - dragging * sine) / data.mass - data.gravity,
            ]
        )

    state = np.array([0, data.start_height, data.forward, data.upward])
    width = duration / data.intervals / 10
    for before, after in pairwise(lift):
        for part in range(10):
            now, middle, later = before + (after - before) * (
                (part + np.array([0, 0.5, 1])) / 10
            )
            k1 = derive(state, now)
            k2 = derive(state + width / 2 * k1, middle)
            k3 = derive(state + width / 2 * k2, middle)
            k4 = derive(state + width * k3, later)
            state = state + width / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return state


@pytest.mark.parametrize(
    ("intervals", "published"),
    [
        (100, 1255.05),
        pytest.param(200, 1248.89, marks=pytest.mark.full_license),
        pytest.param(400, 1247.97, marks=pytest.mark.full_license),
    ],
)
def test_hang_glider(intervals, published):
    data = load(intervals)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(published, REPORT).matches(model.objective_value)

    # Another method to follow the flight ends at almost the same point.
    duration = model.container["duration"].toValue()
    end = fly(data, duration, model.container["lift"].toDense())
    assert end[:2] == pytest.approx([model.objective_value, data.end_height], rel=2e-3)
    assert end[2:] == pytest.approx([data.forward, data.upward], abs=0.01)
