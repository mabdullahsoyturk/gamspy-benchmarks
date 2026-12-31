import gamspy as gp
import numpy as np
import pytest

from minlplib.train_control.data_loader import Data, load
from minlplib.train_control.gamspy_model import build_model


def find_least_energy(data: Data) -> float:
    """Return the least energy in continuous time.

    The train goes at full power up to a speed and may stay there. Then it rolls without
    power and brakes at the end. Integrals over the speed give the time and distance.
    """
    points, weights = np.polynomial.legendre.leggauss(40)
    constant, linear, square = data.drag

    def drag(speed):
        return constant + linear * speed + square * speed**2

    def integrate(function, start: float, end: float) -> float:
        half = (end - start) / 2
        return half * (weights * function((start + end) / 2 + half * points)).sum()

    def add_phases(function, high: float, low: float) -> float:
        return (
            integrate(lambda v: function(v) / (data.most_power - drag(v)), 0, high)
            + integrate(lambda v: function(v) / drag(v), low, high)
            + integrate(lambda v: function(v) / (data.most_braking + drag(v)), 0, low)
        )

    def find_energy(high: float) -> float:
        """Return the energy if this is the highest speed."""

        def find_waiting_time(low: float) -> float:
            return data.time - add_phases(np.ones_like, high, low)

        def find_missing_distance(low: float) -> float:
            distance = add_phases(lambda v: v, high, low)
            return data.length - distance - high * find_waiting_time(low)

        # The later the train brakes, the more distance is missing.
        first, last = 0.0, high
        if find_missing_distance(first) * find_missing_distance(last) > 0:
            return np.inf
        rising = find_missing_distance(last) > 0
        for _ in range(50):
            middle = (first + last) / 2
            if (find_missing_distance(middle) > 0) == rising:
                last = middle
            else:
                first = middle
        if find_waiting_time(first) < -1e-9:
            return np.inf
        start = integrate(
            lambda v: data.most_power * v / (data.most_power - drag(v)), 0, high
        )
        return start + drag(high) * high * find_waiting_time(first)

    speeds = np.linspace(1.3, 3, 341)
    for width in (5e-3, 1e-4, 2e-6):
        best = min(speeds, key=find_energy)
        speeds = np.linspace(best - width, best + width, 101)
    return min(find_energy(speed) for speed in speeds)


# The reference is for continuous time, so few steps need a larger tolerance.
@pytest.mark.parametrize(
    ("steps", "tolerance"),
    [(100, 3e-4), pytest.param(1000, 1e-5, marks=pytest.mark.full_license)],
)
def test_train_control(steps: int, tolerance: float):
    data = load(steps)
    model = build_model(data)
    model.solve(solver="CONOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    energy = find_least_energy(data)
    assert energy == pytest.approx(3.103385, abs=1e-6)
    assert model.objective_value == pytest.approx(energy, rel=tolerance)

    # Drive the train with the forces of the solution.
    m = model.container
    position, speed, engine, brake = (
        list(m[name].toDict().values())
        for name in ("position", "speed", "engine", "brake")
    )
    assert position[0] == speed[0] == speed[-1] == 0
    assert position[-1] == data.length
    assert (engine[0], brake[0]) == (data.most_power, 0)
    assert (engine[-1], brake[-1]) == (0, data.most_braking)
    step = data.time / data.steps
    faster = [
        push - stop - sum(c * v**n for n, c in enumerate(data.drag))
        for push, stop, v in zip(engine, brake, speed, strict=True)
    ]
    for t in range(data.steps):
        assert position[t + 1] - position[t] == pytest.approx(
            step * (speed[t] + speed[t + 1]) / 2, abs=1e-6
        )
        assert speed[t + 1] - speed[t] == pytest.approx(
            step * (faster[t] + faster[t + 1]) / 2, abs=1e-6
        )
    used = step * sum(push * v for push, v in zip(engine, speed, strict=True))
    assert used == pytest.approx(model.objective_value, abs=1e-6)
    assert min(engine) >= 0 and max(engine) <= data.most_power
    assert min(brake) >= 0 and max(brake) <= data.most_braking
