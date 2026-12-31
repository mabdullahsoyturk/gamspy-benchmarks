import gamspy as gp

from common.reference import Published
from minlplib.agricultural_sector_model.data_loader import load
from minlplib.agricultural_sector_model.gamspy_model import build_model

# MINLPLib minimizes the negative of the objective.
SOURCE = "MINLPLib, instance demo7, https://www.minlplib.org/demo7.html"


def test_agricultural_sector_model():
    model = build_model(load())
    model.solve()
    assert model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    assert Published(1589042.386, SOURCE).matches(model.objective_value)
