import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from minlplib.gear_train_design.data_loader import load
from minlplib.gear_train_design.gamspy_model import build_model, get_teeth, solve

SOURCE = "MINLPLib, instance gear4, https://www.minlplib.org/gear4.html"


def test_gear_train_design():
    data = load()
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal

    # The instance multiplies the error of the ratio by a million.
    a, b, c, d = get_teeth(model)
    error = 1e6 * abs((a * b) / (c * d) - data.ratio)
    assert Published(1.643428474, SOURCE).matches(error)

    # No other choice is better. This tries all of them.
    teeth = np.arange(data.min_teeth, data.max_teeth + 1)
    products = np.unique(np.outer(teeth, teeth))
    errors = 1e6 * np.abs(products[:, None] / products[None, :] - data.ratio)
    assert error == pytest.approx(errors.min(), rel=1e-6)
