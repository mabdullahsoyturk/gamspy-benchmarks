import gamspy as gp

from common.reference import Published
from minlplib.economic_load_dispatch.data_loader import load
from minlplib.economic_load_dispatch.gamspy_model import build_model

SOURCE = "MINLPLib, instance dispatch, https://www.minlplib.org/dispatch.html"


def test_economic_load_dispatch():
    model = build_model(load())
    model.solve()
    assert model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    assert Published(3155.287927, SOURCE).matches(model.objective_value)
