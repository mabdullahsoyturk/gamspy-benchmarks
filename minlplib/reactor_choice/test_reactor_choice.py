import gamspy as gp
import pytest

from common.reference import Published
from minlplib.reactor_choice.data_loader import load
from minlplib.reactor_choice.gamspy_model import (
    build_model,
    get_cost,
    get_volumes,
    solve,
)

SOURCE = "MINLPLib, instance kport20, https://www.minlplib.org/kport20.html"


def test_reactor_choice():
    data = load("kport20")
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal

    cost = get_cost(data, get_volumes(model))
    assert Published(31.8092982, SOURCE).matches(cost)
    # The model uses straight lines below the cost curve, so its value is a bound.
    assert cost * (1 - 1e-4) <= model.objective_value <= cost + 1e-6
    assert get_volumes(model) == pytest.approx([132.5, 250])
