import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from minlplib.product_positioning.data_loader import load
from minlplib.product_positioning.gamspy_model import build_model


def test_product_positioning():
    data = load()
    model = build_model(data)
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    # MINLPLib minimizes the loss.
    assert Published(8.06414, "MINLPLib, ex4").matches(model.objective_value)

    feature = pd.Series(model.container["feature"].toDict())
    buy = pd.Series(model.container["buy"].toDict())
    limits = data.features
    assert (feature >= limits["lower"] - 1e-6).all()
    assert (feature <= limits["upper"] + 1e-6).all()
    sums = data.limits[feature.index] @ feature
    assert (sums <= data.limits["most"] + 1e-6).all()

    # A customer who buys the new product finds nothing closer on sale.
    revenue = 0.0
    for customer in data.revenue.index:
        ideal, weight = data.ideal.loc[customer], data.weight.loc[customer]
        on_sale = (weight * (data.products - ideal) ** 2).sum(axis=1).min()
        if buy[str(customer)] > 0.5:
            assert (weight * (feature - ideal) ** 2).sum() <= on_sale + 1e-3
            revenue += data.revenue[customer]
    cost = (limits["cost"] * feature + limits["square_cost"] * feature**2).sum()
    assert revenue - cost == pytest.approx(model.objective_value, abs=1e-5)
