import gamspy as gp

from common.reference import Published
from minlplib.tank_size_design.data_loader import load
from minlplib.tank_size_design.gamspy_model import build_model

SOURCE = "MINLPLib, instance tanksize, https://www.minlplib.org/tanksize.html"


def test_tank_size_design():
    model = build_model(load())
    model.solve()
    assert model.status in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalLocal)
    assert Published(1.268643754, SOURCE).matches(model.objective_value)
