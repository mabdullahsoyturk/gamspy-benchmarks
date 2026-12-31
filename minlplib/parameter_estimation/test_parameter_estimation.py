import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.parameter_estimation.data_loader import Data, load
from minlplib.parameter_estimation.gamspy_model import build_model

ERRORS = {"ex8_4_1": 0.61857276, "ex8_4_3": 0.00464972}


def get_error(data: Data, a: float, b: float) -> float:
    """Add up the squared distance of each point to the curve, found by a search."""
    total = 0
    for _, point in data.points.iterrows():
        low, high = point["x"] - data.reach, point["x"] + data.reach
        for _ in range(8):
            x = np.linspace(low, high, 201)
            y = a + b * x if data.curve == "line" else a + 1 / (x - b)
            distances = (x - point["x"]) ** 2 + (y - point["y"]) ** 2
            best = x[distances.argmin()]
            width = (high - low) / 100
            low, high = best - width, best + width
        total += distances.min()
    return total


@pytest.mark.parametrize(("name", "reference"), ERRORS.items())
def test_parameter_estimation(name: str, reference: float):
    data = load(name)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, abs=1e-8)

    # The corrections are the shortest way to the curve, and other curves are worse.
    a, b = (model.container[symbol].toValue() for symbol in ("a", "b"))
    assert get_error(data, a, b) == pytest.approx(reference, abs=1e-8)
    for change in (-0.01, 0.01):
        assert get_error(data, a + change, b) > reference
        assert get_error(data, a, b + change) > reference


def test_line():
    # For a line, the least error is the smallest eigenvalue of the scatter matrix.
    points = load("ex8_4_1").points
    centered = (points - points.mean()).to_numpy()
    values = np.linalg.eigvalsh(centered.T @ centered)
    assert values[0] == pytest.approx(ERRORS["ex8_4_1"], abs=1e-8)
