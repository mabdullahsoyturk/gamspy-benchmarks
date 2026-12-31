from math import pi, sin

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.winding_factor.data_loader import Data, load
from minlplib.winding_factor.gamspy_model import build_model

SOURCE = "MINLPLib, instance windfac, https://www.minlplib.org/windfac.html"


def factor(data: Data, slots: int, order: int) -> float:
    pole = data.phases * slots
    spread = sin(order * slots * pi / pole / 2) / (slots * sin(order * pi / pole / 2))
    return spread * sin(order * pi / 2 * (pole - data.shortening) / pole)


def test_winding_factor():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalLocal)
    assert Published(0.2544872983, SOURCE).matches(model.objective_value)

    # No other number of slots is better.
    best = min(
        sum(factor(data, slots, order) ** 2 for order in data.harmonics)
        for slots in range(1, data.max_slots + 1)
        if factor(data, slots, 1) >= data.min_factor
    )
    assert model.objective_value == pytest.approx(best)
