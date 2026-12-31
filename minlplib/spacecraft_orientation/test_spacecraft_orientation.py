import gamspy as gp
import numpy as np
import pytest

from minlplib.spacecraft_orientation.data_loader import Data, load
from minlplib.spacecraft_orientation.gamspy_model import SCALE, build_model


def turn(orientation: np.ndarray, rate: np.ndarray) -> np.ndarray:
    """Return how fast the parts of an orientation change (quaternion product)."""
    first, axis = orientation[..., :1], orientation[..., 1:]
    return 0.5 * np.concatenate(
        [
            -(axis * rate).sum(axis=-1, keepdims=True),
            first * rate + np.cross(axis, rate),
        ],
        axis=-1,
    )


def find_others(rate: np.ndarray) -> np.ndarray:
    """Return the product of the other two rates for each axis."""
    return np.roll(rate, 1, axis=-1) * np.roll(rate, 2, axis=-1)


def follow(change, state: np.ndarray, step: float) -> np.ndarray:
    """Take one step of the Runge-Kutta method."""
    k1 = change(state)
    k2 = change(state + step / 2 * k1)
    k3 = change(state + step / 2 * k2)
    k4 = change(state + step * k3)
    return state + step / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def find_least_effort(data: Data) -> float:
    """Return the effort in continuous time of a control that can be the best one.

    By the maximum principle of Pontryagin, each part of the state has a price, and the
    prices at the start decide everything. Newton's method finds the prices that lead to
    the right end. It does this for a short turn first, and then for longer ones.
    """
    control, coupling = np.array(data.control), np.array(data.coupling)

    def change(state: np.ndarray) -> np.ndarray:
        # The columns are orientation, rate, their prices and the effort so far.
        orientation, rate = state[:, :4], state[:, 4:7]
        price, rate_price = state[:, 7:11], state[:, 11:14]
        torque = -control * rate_price
        weighted = coupling * rate_price
        pull = 0.5 * (
            price[:, 1:] * orientation[:, :1]
            - price[:, :1] * orientation[:, 1:]
            + np.cross(price[:, 1:], orientation[:, 1:])
        )
        # Each rate is in the products of the other two axes.
        next_1, next_2 = np.roll(rate, -1, axis=1), np.roll(rate, -2, axis=1)
        push = next_2 * np.roll(weighted, -1, axis=1)
        push = push + next_1 * np.roll(weighted, -2, axis=1)
        return np.concatenate(
            [
                turn(orientation, rate),
                control * torque + coupling * find_others(rate),
                turn(price, rate),
                -pull - push,
                (torque**2).sum(axis=1, keepdims=True) / 2,
            ],
            axis=1,
        )

    def shoot(prices: np.ndarray) -> np.ndarray:
        rows = len(prices)
        begin = np.tile([*data.start, *data.start_rate], (rows, 1))
        state = np.concatenate([begin, prices, np.zeros((rows, 1))], axis=1)
        for _ in range(100):
            state = follow(change, state, data.time / 100)
        return state

    end = np.array(data.end)
    angle = np.arccos(end[0])
    prices = np.zeros(7)
    small = np.array([1e-7] * 4 + [1e-6] * 3)
    for part in np.linspace(0.2, 1, 5):
        axis = np.sin(part * angle) / np.sin(angle) * end[1:]
        target = np.array([np.cos(part * angle), *axis, 0, 0, 0])
        for _ in range(12):
            states = shoot(np.vstack([prices, prices + np.diag(small)]))
            miss = states[0, :7] - target
            slopes = (states[1:, :7] - states[0, :7]).T
            prices = prices - small * np.linalg.lstsq(slopes, miss, rcond=1e-9)[0]
    final = shoot(prices[None, :])[0]
    assert abs(final[:7] - target).max() < 1e-9
    return final[14]


@pytest.mark.parametrize(
    ("steps", "tolerance"),
    [(50, 1e-3), pytest.param(200, 1e-4, marks=pytest.mark.full_license)],
)
def test_spacecraft_orientation(steps: int, tolerance: float):
    data = load(steps)
    model = build_model(data)
    model.solve(solver="CONOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    # With more steps, the model gets closer to continuous time.
    effort = find_least_effort(data)
    assert effort == pytest.approx(1.85961e-5, rel=1e-5)
    assert model.objective_value / SCALE == pytest.approx(effort, rel=tolerance)

    # Apply the torques without the model, and look where the spacecraft ends.
    values = np.array(list(model.container["torque"].toDict().values()))
    torques = values.reshape(-1, 3)[:steps]
    used = data.time / steps / 2 * (torques**2).sum()
    assert used == pytest.approx(model.objective_value / SCALE, rel=1e-6)
    state = np.array([*data.start, *data.start_rate], dtype=float)
    for torque in torques:

        def change(state: np.ndarray, torque: np.ndarray = torque) -> np.ndarray:
            orientation, rate = state[:4], state[4:]
            speed_up = np.array(data.control) * torque
            speed_up = speed_up + np.array(data.coupling) * find_others(rate)
            return np.concatenate([turn(orientation, rate), speed_up])

        state = follow(change, state, data.time / steps)
    assert state[:4] == pytest.approx(np.array(data.end), abs=1e-3)
    assert state[4:] == pytest.approx(np.zeros(3), abs=1e-5)
