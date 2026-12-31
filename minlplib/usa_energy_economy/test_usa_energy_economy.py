import gamspy as gp

from common.reference import Published
from minlplib.usa_energy_economy.data_loader import load
from minlplib.usa_energy_economy.gamspy_model import build_model

REFERENCE = Published(15.29467564, "MINLPLib, etamac, with the sign changed")


def test_usa_energy_economy():
    model = build_model(load())
    model.solve()
    assert model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    assert REFERENCE.matches(model.objective_value)
