import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.goddard_rocket.data_loader import Data, load
from cops.goddard_rocket.gamspy_model import build_model

REPORT = "COPS 3.0, Table 10.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def find_highest(data: Data) -> float:
    """Return the highest altitude, from what is known about the best flight.

    The rocket first uses its full thrust. Then it keeps a balance between losing energy
    to the drag (if it is too fast) and to gravity (if it is too slow), until the fuel
    is used up. After that, it flies on without thrust.
    """

    def move(state, thrust):
        altitude, speed, mass = state
        drag = data.drag * speed**2 * np.exp(-data.thinning * (altitude - data.ground))
        acceleration = (thrust - drag) / mass - data.gravity / altitude**2
        return np.array([speed, acceleration, -thrust / data.exhaust])

    def balance(state):
        altitude, speed, mass = state
        drag = data.drag * speed**2 * np.exp(-data.thinning * (altitude - data.ground))
        return drag * (1 + speed / data.exhaust) - mass * data.gravity / altitude**2

    def keep_balance(state):
        """Return the thrust for which the balance doesn't change."""

        def change(thrust):
            step = 1e-6 * move(state, thrust)
            return balance(state + step) - balance(state - step)

        return change(0) / (change(0) - change(1))

    def fly(state, thrust, is_over, width=1e-4):
        """Follow the flight with the Runge-Kutta method until this phase is over."""
        while width > 1e-12:
            k1 = move(state, thrust(state))
            k2 = move(state + width / 2 * k1, thrust(state + width / 2 * k1))
            k3 = move(state + width / 2 * k2, thrust(state + width / 2 * k2))
            k4 = move(state + width * k3, thrust(state + width * k3))
            after = state + width / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            if is_over(after):
                width /= 2
            else:
                state = after
        return state

    state = np.array([data.ground, 0, data.full])
    state = fly(state, lambda _: data.max_thrust, lambda s: balance(s) > 0)
    state = fly(state, keep_balance, lambda s: s[2] < data.empty)
    state = fly(state, lambda _: 0, lambda s: s[1] < 0)
    return state[0]


@pytest.mark.parametrize(
    "intervals", [200, pytest.param(400, marks=pytest.mark.full_license)]
)
def test_goddard_rocket(intervals):
    data = load(intervals)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(1.01283, REPORT).matches(model.objective_value)

    # The rocket rises by little more than 0.01, so compare how far it rises.
    risen = model.objective_value - data.ground
    assert risen == pytest.approx(find_highest(data) - data.ground, rel=2e-4)
