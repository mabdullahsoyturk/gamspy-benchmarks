import gamspy as gp
import pytest

from common.reference import Published
from minlplib.fuel_scheduling.data_loader import load
from minlplib.fuel_scheduling.gamspy_model import build_model

SOURCE = "MINLPLib, instance fuel, https://www.minlplib.org/fuel.html"


def test_fuel_scheduling():
    data = load()
    model = build_model(data)
    model.solve(solver="cplex", options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(8566.118962, SOURCE).matches(model.objective_value)

    # The model allows burning more oil than needed, but the solution doesn't do it.
    on, power, burned = (
        model.container[name].records["level"] for name in ("on", "oil_power", "burned")
    )
    needed = (
        data.oil_fixed * on + data.oil_linear * power + data.oil_quadratic * power**2
    )
    assert burned.tolist() == pytest.approx(needed.tolist(), rel=1e-4)
