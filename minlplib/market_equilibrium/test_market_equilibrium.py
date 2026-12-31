import gamspy as gp
import pandas as pd
import pytest

from minlplib.market_equilibrium.data_loader import load
from minlplib.market_equilibrium.gamspy_model import build_model, fit_demand


def test_market_equilibrium():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalGlobal

    # An equilibrium can be checked without a published value.
    price, wage, make = (
        pd.Series(model.container[name].toDict()) for name in ("price", "wage", "make")
    )
    make.index = make.index.set_levels([1, 2, 3], level=1)
    total = make.groupby(level=0).sum()
    income = data.ownership.mul(data.endowment * wage).sum(axis=1)
    needs, shares = fit_demand(data)
    remaining = income - needs.mul(price, axis=0).sum()
    consumption = needs + (shares * remaining).div(price, axis=0)

    # The households spend their income. As on MINLPLib, the difference is 0.
    assert consumption.mul(price, axis=0).sum().to_dict() == pytest.approx(
        income.to_dict()
    )
    # All goods are sold, also the first one, whose market isn't part of the model.
    supply = total - data.inputs @ total
    assert supply.to_dict() == pytest.approx(consumption.sum(axis=1).to_dict())
    # All resources are used, because they have a positive price.
    used = data.resource_needs.mul(make, axis=0).sum()
    assert (wage > 0).all()
    assert used.to_dict() == pytest.approx(data.endowment.to_dict())
    # No technology makes a profit, and those in use don't make a loss.
    cost = data.resource_needs @ wage + (data.inputs.T @ price).reindex(
        data.resource_needs.index, level=0
    )
    profit = price.reindex(cost.index, level=0) - cost
    assert (profit < 1e-6).all()
    assert profit[make > 1e-6].abs().max() < 1e-6


def test_demand_fits_the_data():
    data = load()
    needs, shares = fit_demand(data)
    income = data.consumption.mul(data.prices, axis=0).sum()
    remaining = income - needs.mul(data.prices, axis=0).sum()
    consumption = needs + (shares * remaining).div(data.prices, axis=0)
    pd.testing.assert_frame_equal(
        consumption, data.consumption, check_dtype=False, check_exact=False
    )
