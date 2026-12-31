import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from minlplib.autocorrelated_sequences.data_loader import Data, load
from minlplib.autocorrelated_sequences.gamspy_model import (
    OPTIONS,
    build_model,
    find_constant,
)


def add_squares(signs: np.ndarray, data: Data) -> np.ndarray:
    """Return the sum of the squares for each row of signs."""
    result = np.zeros(len(signs), dtype=int)
    for start in range(data.length - data.window + 1):
        part = signs[:, start : start + data.window]
        for distance in range(1, data.window):
            products = part[:, :-distance] * part[:, distance:]
            result += products.sum(axis=1) ** 2
    return result


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("autocorr_bern20-03", -72),
        ("autocorr_bern20-05", -416),
        ("autocorr_bern20-10", -2936),
        ("autocorr_bern35-04", -384),
    ],
)
def test_autocorrelated_sequences(name: str, reference: int):
    data = load(name)
    model = build_model(data)
    model.solve(options=OPTIONS)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    # The solver proves that nothing is better by 1 or more.
    assert model.objective_estimation > model.objective_value - 1
    published = Published(reference, f"MINLPLib, {name}", integer=True)
    assert published.matches(model.objective_value - find_constant(data))

    plus = np.array(list(model.container["plus"].toDict().values()))
    signs = 2 * plus.round().astype(int) - 1
    assert add_squares(signs[None, :], data)[0] == round(model.objective_value)


def test_all_sequences():
    """The published value of this instance is that of a polynomial with mistakes."""
    data = load("autocorr_bern20-15")
    bits = (np.arange(2**19)[:, None] >> np.arange(20)) & 1
    best = min(add_squares(2 * part - 1, data).min() for part in np.split(bits, 16))
    reference = Proven(-5920, "CPLEX", integer=True)
    assert reference.matches(best - find_constant(data))

    model = build_model(data)
    model.solve(options=OPTIONS)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value - find_constant(data))
