"""Multi-period portfolio optimization: improve a portfolio, but limit the costs."""

import sys

import gamspy as gp

from or_library.multi_period_portfolio_optimization.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.assets["asset"], description="assets")
    j = gp.Alias(m, "j", i)
    d = gp.Set(m, "d", records=["buy", "sell"], description="directions of a trade")

    # Parameters
    def add_parameter(name: str, description: str) -> gp.Parameter:
        records = data.assets[["asset", name]]
        return gp.Parameter(m, name, domain=i, records=records, description=description)

    def add_trade_parameter(name: str, description: str) -> gp.Parameter:
        columns = data.assets[["asset", f"{name}_buy", f"{name}_sell"]]
        records = columns.set_axis(["asset", "buy", "sell"], axis=1).melt("asset")
        return gp.Parameter(
            m, name, domain=[i, d], records=records, description=description
        )

    mean = add_parameter("mean", "mean return of an asset")
    deviation = add_parameter("deviation", "standard deviation of the return")
    price = add_parameter("price", "price of one unit")
    held = add_parameter("held", "units in the current portfolio")
    fixed = add_trade_parameter("fixed", "cost of a trade of any size")
    unit = add_trade_parameter("unit", "cost of a trade for each unit")
    least = add_trade_parameter("least", "smallest trade in units")
    most = add_trade_parameter("most", "largest trade in units")
    correlation = gp.Parameter(
        m,
        "correlation",
        domain=[i, j],
        records=data.correlations,
        description="correlation between the returns of two assets",
    )
    covariance = gp.Parameter(
        m,
        "covariance",
        domain=[i, j],
        description="covariance between the returns of two assets",
    )
    # The returns are in percent here. Otherwise, the variances would be so small that
    # the solver reports solutions as optimal that aren't.
    covariance[i, j] = correlation[i, j] * (100 * deviation[i]) * (100 * deviation[j])
    # The correlations are rounded, so some portfolios could have a slightly negative
    # variance. A tiny addition avoids this, because the objective must be convex.
    covariance[i, i] = (1 + 1e-8) * gp.math.sqr(100 * deviation[i])
    money = gp.Parameter(m, "money", description="money before paying for the trades")
    money[...] = gp.Sum(i, price[i] * held[i]) + data.cash

    # Variables
    units = gp.Variable(
        m,
        "units",
        type="positive",
        domain=i,
        description="units in the new portfolio",
    )
    share = gp.Variable(
        m,
        "share",
        type="positive",
        domain=i,
        description="share of the money that is in an asset",
    )
    hold = gp.Variable(
        m,
        "hold",
        type="binary",
        domain=i,
        description="1 if the new portfolio has the asset",
    )
    amount = gp.Variable(
        m, "amount", type="positive", domain=[i, d], description="units in a trade"
    )
    trade = gp.Variable(
        m, "trade", type="binary", domain=[i, d], description="1 if there is a trade"
    )
    cost = gp.Variable(m, "cost", type="positive", description="cost of all trades")
    cost.up[...] = data.budget

    # Equations
    change_units = gp.Equation(
        m, "change_units", domain=i, description="trades change the portfolio"
    )
    change_units[i] = units[i] == held[i] + amount[i, "buy"] - amount[i, "sell"]
    least_trade = gp.Equation(
        m, "least_trade", domain=[i, d], description="smallest size of a trade"
    )
    least_trade[i, d] = amount[i, d] >= least[i, d] * trade[i, d]
    most_trade = gp.Equation(
        m, "most_trade", domain=[i, d], description="largest size of a trade"
    )
    most_trade[i, d] = amount[i, d] <= most[i, d] * trade[i, d]
    one_direction = gp.Equation(
        m, "one_direction", domain=i, description="don't buy and sell the same asset"
    )
    one_direction[i] = gp.Sum(d, trade[i, d]) <= 1
    add_costs = gp.Equation(m, "add_costs", description="cost of all trades")
    add_costs[...] = cost == gp.Sum(
        [i, d], fixed[i, d] * trade[i, d] + unit[i, d] * amount[i, d]
    )
    spend_all = gp.Equation(
        m, "spend_all", description="all money is invested or pays for the trades"
    )
    spend_all[...] = gp.Sum(i, price[i] * units[i]) == money - cost
    set_share = gp.Equation(
        m, "set_share", domain=i, description="share of the money in an asset"
    )
    set_share[i] = share[i] == price[i] * units[i] / money
    reach_target = gp.Equation(
        m, "reach_target", description="mean return of the new portfolio"
    )
    reach_target[...] = gp.Sum(i, (mean[i] - data.target) * share[i]) >= 0
    mark_held = gp.Equation(
        m, "mark_held", domain=i, description="assets that the new portfolio has"
    )
    mark_held[i] = share[i] <= hold[i]
    few_assets = gp.Equation(m, "few_assets", description="limited number of assets")
    few_assets[...] = gp.Sum(i, hold[i]) <= data.count

    return gp.Model(
        m,
        "rebalance",
        equations=m.getEquations(),
        problem="MIQCP",
        sense="min",
        objective=gp.Sum([i, j], covariance[i, j] * share[i] * share[j]),
    )


def get_units(model: gp.Model) -> dict[int, float]:
    """Return the units of each asset in the new portfolio."""
    units = model.container["units"].toDict()
    return {int(i): value for i, value in units.items() if value > 1e-4}


def main(name: str = "portreb1") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    cost = model.container["cost"].toValue()
    print(f"{name}: variance {model.objective_value:.6f}, cost of trades {cost:.0f}")
    held = data.assets.set_index("asset")["held"]
    for asset, units in get_units(model).items():
        print(f"  asset {asset}: {units:.1f} units instead of {held[asset]:.0f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
