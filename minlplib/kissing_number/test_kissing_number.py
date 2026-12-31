import numpy as np
import pytest

from common.reference import Published
from minlplib.kissing_number.data_loader import load
from minlplib.kissing_number.gamspy_model import choose_starts, known_arrangement, solve


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("knp3-12", 1.10557281),
        ("knp4-24", 1),
        ("knp5-40", 1),
    ],
)
def test_kissing_number(name: str, value: float):
    data = load(name)
    model = solve(data, choose_starts(data, 3))
    assert model.objective_value == pytest.approx(value, abs=1e-6)

    # Check the arrangement: the balls touch the central one but not each other.
    x = model.container["x"].toDense()
    assert np.linalg.norm(x, axis=1) == pytest.approx(np.ones(data.balls))
    distances = np.linalg.norm(x[:, None] - x[None], axis=2)
    np.fill_diagonal(distances, np.inf)
    assert distances.min() ** 2 == pytest.approx(value, abs=1e-6)


def test_disturbed_arrangement():
    # The solver finds the way back to the best arrangement of 24 balls.
    data = load("knp4-24")
    noise = np.random.default_rng(0).normal(scale=0.1, size=(24, 4))
    start = known_arrangement(4) + noise
    model = solve(data, [start / np.linalg.norm(start, axis=1, keepdims=True)])
    assert Published(1, "MINLPLib, knp4-24").matches(model.objective_value)
