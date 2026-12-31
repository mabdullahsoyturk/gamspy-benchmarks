import gamspy as gp

from common.reference import Published
from minlplib.just_in_time_flow_shop.data_loader import load
from minlplib.just_in_time_flow_shop.gamspy_model import build_model, solve

SOURCE = "MINLPLib, instance jit1, https://www.minlplib.org/jit1.html"


def test_just_in_time_flow_shop():
    model = build_model(load())
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(173983.33, SOURCE).matches(model.objective_value)
