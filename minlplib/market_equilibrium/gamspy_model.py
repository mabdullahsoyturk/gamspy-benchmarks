"""Market equilibrium: prices at which all markets of a small economy clear."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.market_equilibrium.data_loader import Data, load


def fit_demand(data: Data) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the basic needs and the shares of the income above them.

    With these numbers, the households buy what they bought before the change if prices
    and incomes stay the same, and react to a higher income as given.
    """
    spending = data.consumption.mul(data.prices, axis=0)
    income = spending.sum()
    shares = data.income_elasticity * spending / income
    shares /= shares.sum()
    extra = -shares * income / data.money_flexibility
    needs = data.consumption - extra.div(data.prices, axis=0)
    return needs, shares


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    needs, shares = fit_demand(data)
    first_good = data.prices.index[0]

    # Sets
    i = gp.Set(m, "i", records=data.prices.index, description="goods")
    j = gp.Alias(m, "j", i)
    h = gp.Set(m, "h", records=data.ownership.index, description="households")
    k = gp.Set(m, "k", records=data.endowment.index, description="resources")
    technologies = data.resource_needs.index.unique("technology")
    t = gp.Set(m, "t", records=technologies, description="technologies")

    # Parameters
    inputs = gp.Parameter(
        m,
        "inputs",
        domain=[i, j],
        records=data.inputs,
        uels_on_axes=True,
        description="amount of good i for one unit of good j",
    )
    resource_needs = gp.Parameter(
        m,
        "resource_needs",
        domain=[i, t, k],
        records=data.resource_needs.rename_axis(columns="resource").stack(),
        description="amount of resource k for one unit of good i with technology t",
    )
    endowment = gp.Parameter(
        m,
        "endowment",
        domain=k,
        records=data.endowment,
        description="amount of resource k",
    )
    ownership = gp.Parameter(
        m,
        "ownership",
        domain=[h, k],
        records=data.ownership,
        uels_on_axes=True,
        description="part of resource k that household h owns",
    )
    basic_need = gp.Parameter(
        m,
        "basic_need",
        domain=[i, h],
        records=needs,
        uels_on_axes=True,
        description="amount of good i that household h buys first",
    )
    share = gp.Parameter(
        m,
        "share",
        domain=[i, h],
        records=shares,
        uels_on_axes=True,
        description="part of the remaining income that household h spends on good i",
    )

    # Variables
    price = gp.Variable(
        m, "price", type="positive", domain=i, description="price of good i"
    )
    wage = gp.Variable(
        m, "wage", type="positive", domain=k, description="price of resource k"
    )
    make = gp.Variable(
        m,
        "make",
        type="positive",
        domain=[i, t],
        description="amount of good i made with technology t",
    )
    price.lo[i] = 0.01  # the demand is not defined at a price of 0
    price.l[i] = 1
    wage.l[k] = 0.1
    make.l[i, t] = 100
    # Only the ratios of the prices matter, so one price can have any value.
    price.fx[first_good] = data.prices[first_good]

    # Equations
    # Each one belongs to a variable. Either it holds with equality, or the variable is
    # 0.
    income = gp.Sum(k, ownership[h, k] * endowment[k] * wage[k])
    remaining_income = income - gp.Sum(j, basic_need[j, h] * price[j])
    demand = gp.Sum(h, basic_need[i, h] + share[i, h] * remaining_income / price[i])

    goods_market = gp.Equation(
        m, "goods_market", domain=i, description="a good in excess has no price"
    )
    goods_market[i] = (
        gp.Sum(t, make[i, t]) >= gp.Sum([j, t], inputs[i, j] * make[j, t]) + demand
    )

    resource_market = gp.Equation(
        m, "resource_market", domain=k, description="a resource in excess has no price"
    )
    resource_market[k] = endowment[k] >= gp.Sum(
        [i, t], resource_needs[i, t, k] * make[i, t]
    )

    no_profit = gp.Equation(
        m, "no_profit", domain=[i, t], description="a technology with a loss isn't used"
    )
    no_profit[i, t] = (
        gp.Sum(j, inputs[j, i] * price[j])
        + gp.Sum(k, resource_needs[i, t, k] * wage[k])
        >= price[i]
    )

    return gp.Model(
        m,
        "market_equilibrium",
        matches={goods_market: price, resource_market: wage, no_profit: make},
        problem="MCP",
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No equilibrium found: {model.status.name}")

    for name in ("price", "wage"):
        for label, value in model.container[name].toDict().items():
            print(f"{name} of {label}: {value:.4f}")
    for (good, technology), amount in model.container["make"].toDict().items():
        if amount > 1e-6:
            print(f"{good} with technology {technology}: {amount:,.1f}")


if __name__ == "__main__":
    main()
