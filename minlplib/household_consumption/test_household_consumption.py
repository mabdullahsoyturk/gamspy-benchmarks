import gamspy as gp

from common.reference import Published
from minlplib.household_consumption.data_loader import load
from minlplib.household_consumption.gamspy_model import build_model

# MINLPLib minimizes the negative of the objective.
SOURCE = "MINLPLib, instance hhfair, https://www.minlplib.org/hhfair.html"


def test_household_consumption():
    model = build_model(load())
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(87.15903761, SOURCE).matches(model.objective_value)
