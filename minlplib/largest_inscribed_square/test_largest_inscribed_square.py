import numpy as np
import pytest

from common.reference import Published
from minlplib.largest_inscribed_square.data_loader import load
from minlplib.largest_inscribed_square.gamspy_model import solve


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("inscribedsquare01", 0.99007474),
        ("inscribedsquare02", 0.96801458),
        ("inscribedsquare03", 23.84938133),
    ],
)
def test_inscribed_square(name: str, reference: float):
    curve = load(name)
    model = solve(curve)
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)

    # Compute the corners from the angles and measure the four sides and diagonals.
    angles = np.array([model.container["angle"].toDict()[corner] for corner in "abcd"])
    assert (np.abs(angles) <= np.pi + 1e-9).all()
    x, y = curve(angles, np)
    corners = x + 1j * y
    sides = np.abs(np.roll(corners, -1) - corners)
    diagonals = np.abs(corners[2:] - corners[:2])
    assert sides**2 == pytest.approx(reference, rel=1e-4)
    assert diagonals**2 == pytest.approx(2 * reference, rel=1e-4)
