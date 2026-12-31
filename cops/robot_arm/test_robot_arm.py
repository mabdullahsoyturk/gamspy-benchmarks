from itertools import pairwise

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.robot_arm.data_loader import Data, load
from cops.robot_arm.gamspy_model import build_model

REPORT = "COPS 3.0, Table 8.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def solve(data: Data) -> tuple[float, np.ndarray]:
    """Return the duration, and the forces with a row for each time point."""
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    force = model.container["force"].toDense()
    assert np.abs(force).max() < 1 + 1e-6
    return model.objective_value, force


def move_arm(data: Data, duration: float, force: np.ndarray) -> np.ndarray:
    """Follow the movement with the Runge-Kutta method.

    Returns the positions and speeds at the end.
    """

    def derive(state, push):
        reach, _, tilt, *speed = state
        inertia = ((data.arm - reach) ** 3 + reach**3) / 3
        resistance = [data.arm, inertia * np.sin(tilt) ** 2, inertia]
        return np.array([*speed, *(push / resistance)])

    state = np.array([*data.start.values(), 0, 0, 0])
    width = duration / data.intervals
    for before, after in pairwise(force):
        middle = (before + after) / 2
        k1 = derive(state, before)
        k2 = derive(state + width / 2 * k1, middle)
        k3 = derive(state + width / 2 * k2, middle)
        k4 = derive(state + width * k3, after)
        state = state + width / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return state


@pytest.mark.full_license
def test_robot_arm():
    duration, _ = solve(load(200))
    assert Published(9.14138, REPORT).matches(duration)


def test_time_does_not_go_back():
    # Going back in time with opposite speeds would follow the same equations.
    model = build_model(load(20))
    duration = model.container["duration"]
    speed = model.container["speed"]
    i, a = speed.domain
    duration.l[...] = -duration.l
    speed.l[i, a] = -speed.l[i, a]
    model.solve()
    assert model.status != gp.ModelStatus.Unbounded
    assert model.objective_value >= 0


def test_fewer_intervals():
    # The report starts with 200 intervals. The error of the trapezoidal rule is four
    # times smaller with twice as many intervals, so the report's values for 200 and 400
    # intervals tell what to expect for 100.
    exact = 9.14101 - (9.14138 - 9.14101) / 3
    data = load(100)
    duration, force = solve(data)
    assert duration == pytest.approx(exact + 4 * (9.14138 - exact), rel=1e-4)

    # Applying the forces without the trapezoidal rule brings the arm to its goal.
    end = move_arm(data, duration, force)
    assert end == pytest.approx([*data.end.values(), 0, 0, 0], abs=0.001)
