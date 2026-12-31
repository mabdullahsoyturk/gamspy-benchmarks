import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from minlplib.korea_equilibrium.data_loader import load
from minlplib.korea_equilibrium.gamspy_model import build_model, consumption_index

REFERENCE = Published(339.2130, "MINLPLib, solution point 1 of korcns")


def test_korea_equilibrium():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.solve_status == gp.SolveStatus.NormalCompletion
    assert model.status in (gp.ModelStatus.Solved, gp.ModelStatus.SolvedUnique)
    assert REFERENCE.matches(consumption_index(model, data))

    value = {
        name: pd.Series(model.container[name].toDict())
        for name in ("price", "output_price", "net_price", "output", "imports")
    }
    premium = model.container["premium"].toValue()
    investment = model.container["investment"].toValue()
    sectors = data.sectors

    # All savings are invested. The model has no equation for this, but it follows
    # from the others, so it shows that no money is lost.
    imports = sectors["world_import_price"] * value["imports"]
    income = (
        value["net_price"].dot(value["output"])
        + data.foreign_loans
        + premium * imports.sum()
    )
    taxes = (
        data.income_tax * income
        + (sectors["indirect_tax"] * value["output_price"]).dot(value["output"])
        + sectors["tariff"].dot(imports)
    )
    government = data.government_consumption * sectors["government_share"].dot(
        value["price"]
    )
    savings = (
        data.saving_rate * (1 - data.income_tax) * income
        + taxes
        - government
        + data.foreign_saving
    )
    assert investment == pytest.approx(savings)

    # The equilibrium is close to what was observed.
    assert value["output"].to_dict() == pytest.approx(
        data.base_year["output"].to_dict(), rel=0.01
    )
