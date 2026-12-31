import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from minlplib.cameroon_equilibrium.data_loader import load
from minlplib.cameroon_equilibrium.gamspy_model import build_model, consumption_index

REFERENCE = Published(191.7346, "MINLPLib, solution point 1 of camcns")


def test_cameroon_equilibrium():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.solve_status == gp.SolveStatus.NormalCompletion
    assert model.status in (gp.ModelStatus.Solved, gp.ModelStatus.SolvedUnique)
    assert REFERENCE.matches(consumption_index(model, data))

    value = {
        name: pd.Series(model.container[name].toDict())
        for name in ("price", "output", "imports", "exports", "export_price")
    }

    # Imports are paid by exports and foreign money. The model has no equation for
    # this, but it follows from the others, so it shows that no money is lost.
    tariff = data.sectors["tariff"]
    paid_abroad = (value["imports"] / (1 + tariff)).sum()
    earned_abroad = (value["exports"] * value["export_price"]).sum()
    assert paid_abroad == pytest.approx(earned_abroad + data.foreign_saving)

    # The parameters are fitted, so the model has to give back the base year.
    assert (value["price"] - 1).abs().max() < 1e-3
    assert value["output"].to_dict() == pytest.approx(
        data.sectors["output"].to_dict(), rel=1e-3
    )
