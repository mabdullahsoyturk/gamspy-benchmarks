import gamspy as gp

from common.reference import Published
from minlplib.chemical_equilibrium.data_loader import load
from minlplib.chemical_equilibrium.gamspy_model import build_model

SOURCE = "MINLPLib, instance chem, https://www.minlplib.org/chem.html"


def test_chemical_equilibrium():
    model = build_model(load())
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(-47.70651483, SOURCE).matches(model.objective_value)
