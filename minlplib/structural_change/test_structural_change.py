import gamspy as gp

from common.reference import Published
from minlplib.structural_change.data_loader import load
from minlplib.structural_change.gamspy_model import build_model

# MINLPLib minimizes the negative of the objective.
SOURCE = "MINLPLib, instance chenery, https://www.minlplib.org/chenery.html"


def test_structural_change():
    model = build_model(load())
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(1058.919856, SOURCE).matches(model.objective_value)
