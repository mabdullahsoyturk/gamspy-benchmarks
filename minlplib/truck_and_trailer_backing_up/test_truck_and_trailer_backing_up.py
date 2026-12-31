import numpy as np
import pytest

from common.reference import Published
from minlplib.truck_and_trailer_backing_up.data_loader import load
from minlplib.truck_and_trailer_backing_up.gamspy_model import solve


def check(steps: int) -> float:
    """Solve the model, check the way without GAMSPy and return the objective."""
    data = load(steps)
    model = solve(data)
    m = model.container
    state, steering = m["state"].toDense(), m["steering"].toDense()
    length = m["length"].toValue()
    assert state[0] == pytest.approx(list(data.start.values()))
    assert state[-1] == pytest.approx(list(data.end.values()))
    assert (np.abs(steering) <= data.most_steering + 1e-9).all()

    direction, bend = state[:, 0], state[:, 1]
    speeds = [steering, steering - np.sin(bend), np.cos(direction), np.sin(direction)]
    rates = np.stack(speeds, axis=1)
    average = (rates[1:] + rates[:-1]) / 2
    assert np.diff(state, axis=0) == pytest.approx(length / steps * average, abs=1e-6)
    changes = (np.diff(steering) ** 2).sum() * steps / length
    objective = length + data.smoothing * changes
    assert model.objective_value == pytest.approx(objective)
    return objective


def test_few_steps():
    # Fewer steps give a slightly longer way.
    assert check(100) == pytest.approx(5.90099, rel=1e-4)


@pytest.mark.full_license
def test_published_steps():
    assert Published(5.89943, "MINLPLib, truck").matches(check(1000))
