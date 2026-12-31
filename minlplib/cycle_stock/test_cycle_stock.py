import gamspy as gp

from common.reference import Published
from minlplib.cycle_stock.data_loader import load
from minlplib.cycle_stock.gamspy_model import build_model, solve

SOURCE = "MINLPLib, instance stockcycle, https://www.minlplib.org/stockcycle.html"


def test_cycle_stock():
    model = build_model(load())
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(119948.6883, SOURCE).matches(model.objective_value)
