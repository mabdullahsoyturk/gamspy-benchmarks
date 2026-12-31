import gamspy as gp

from common.reference import Published
from minlplib.hydrothermal_scheduling.data_loader import load
from minlplib.hydrothermal_scheduling.gamspy_model import build_model

SOURCE = "MINLPLib, instance hydro, https://www.minlplib.org/hydro.html"


def test_hydrothermal_scheduling():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)

    # The instance multiplies the cost by the number of periods. The README explains it.
    value = model.objective_value * len(data.demand)
    assert Published(4366944.16, SOURCE).matches(value)
