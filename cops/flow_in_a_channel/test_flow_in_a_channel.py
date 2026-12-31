import gamspy as gp
import numpy as np
import pytest

from cops.flow_in_a_channel.data_loader import load
from cops.flow_in_a_channel.gamspy_model import build_model


def follow_flow(start: np.ndarray, reynolds: float, steps: int) -> np.ndarray:
    """Follow the differential equation from its start with the Runge-Kutta method.

    Returns the potential and its first three derivatives at each step.
    """

    def derive(u):
        return np.array([*u[1:], reynolds * (u[1] * u[2] - u[0] * u[3])])

    width = 1 / steps
    values = [start]
    for _ in range(steps):
        u = values[-1]
        k1 = derive(u)
        k2 = derive(u + width / 2 * k1)
        k3 = derive(u + width / 2 * k2)
        k4 = derive(u + width * k3)
        values.append(u + width / 6 * (k1 + 2 * k2 + 2 * k3 + k4))
    return np.array(values)


def solve(intervals: int, reynolds: float) -> np.ndarray:
    model = build_model(load(intervals, reynolds))
    model.solve()
    assert model.status in (gp.ModelStatus.Solved, gp.ModelStatus.SolvedUnique)
    # A square system: every variable that isn't fixed has its own equation.
    assert model.num_variables == model.num_equations + 4
    return model.container["flow"].toDense()


@pytest.mark.parametrize(
    ("intervals", "reynolds"),
    [
        (40, 10),
        (40, 100),
        pytest.param(200, 10, marks=pytest.mark.full_license),
        pytest.param(200, 1000, marks=pytest.mark.full_license),
    ],
)
def test_flow_in_a_channel(intervals, reynolds):
    flow = solve(intervals, reynolds)
    assert flow[0, :2] == pytest.approx([0, 0])
    assert flow[-1, :2] == pytest.approx([1, 0])

    # COPS has no reference value, because there is nothing to optimize. Instead, follow
    # the equation from the start that the model found. This leads to the same flow.
    followed = follow_flow(flow[0], reynolds, steps=8000)[:: 8000 // intervals]
    assert followed[:, :2] == pytest.approx(flow[:, :2], abs=1e-6)


def test_default():
    # The report uses this Reynolds number.
    assert load(40).reynolds == 10


def test_flow_without_inertia():
    # For a Reynolds number of 0, the flow is 3 t^2 - 2 t^3.
    flow = solve(intervals=10, reynolds=0)
    position = np.linspace(0, 1, 11)
    assert flow[:, 0] == pytest.approx(3 * position**2 - 2 * position**3)
