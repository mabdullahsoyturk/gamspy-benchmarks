import gamspy as gp

from common.reference import Published
from minlplib.bulkhead_design.data_loader import load
from minlplib.bulkhead_design.gamspy_model import build_model

SOURCE = "MINLPLib, instance shiporig, https://www.minlplib.org/shiporig.html"


def test_bulkhead_design():
    model = build_model(load())
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(5.54091471, SOURCE).matches(model.objective_value)
