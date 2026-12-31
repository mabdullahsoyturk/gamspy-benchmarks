"""Index tracking: a few stocks whose returns follow those of a stock index."""

import sys

import gamspy as gp

from or_library.index_tracking.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.stocks["stock"], description="stocks")
    t = gp.Set(m, "t", records=data.index["week"], description="weeks")
    d = gp.Set(m, "d", records=["buy", "sell"], description="directions of a trade")

    # Parameters
    stock_return = gp.Parameter(
        m,
        "stock_return",
        domain=[i, t],
        records=data.returns,
        description="logarithmic return of a stock in percent",
    )
    index_return = gp.Parameter(
        m,
        "index_return",
        domain=t,
        records=data.index,
        description="logarithmic return of the index in percent",
    )
    held = gp.Parameter(
        m,
        "held",
        domain=i,
        records=data.stocks,
        description="share of a stock in the current portfolio",
    )
    most = gp.Parameter(m, "most", domain=[i, d], description="largest trade")
    most[i, "buy"] = 1
    most[i, "sell"] = held[i]

    # Variables
    # All shares are parts of the money before paying for the trades.
    share = gp.Variable(
        m,
        "share",
        type="positive",
        domain=i,
        description="share of a stock in the new portfolio",
    )
    hold = gp.Variable(
        m,
        "hold",
        type="binary",
        domain=i,
        description="1 if the new portfolio has the stock",
    )
    amount = gp.Variable(
        m, "amount", type="positive", domain=[i, d], description="size of a trade"
    )
    trade = gp.Variable(
        m, "trade", type="binary", domain=[i, d], description="1 if there is a trade"
    )
    cost = gp.Variable(m, "cost", type="positive", description="cost of all trades")
    cost.up[...] = data.budget
    gap = gp.Variable(
        m,
        "gap",
        type="positive",
        domain=t,
        description="difference between the returns of the portfolio and the index",
    )

    # Equations
    change_share = gp.Equation(
        m, "change_share", domain=i, description="trades change the portfolio"
    )
    change_share[i] = share[i] == held[i] + amount[i, "buy"] - amount[i, "sell"]
    most_trade = gp.Equation(
        m, "most_trade", domain=[i, d], description="largest size of a trade"
    )
    most_trade[i, d] = amount[i, d] <= most[i, d] * trade[i, d]
    one_direction = gp.Equation(
        m, "one_direction", domain=i, description="don't buy and sell the same stock"
    )
    one_direction[i] = gp.Sum(d, trade[i, d]) <= 1
    add_costs = gp.Equation(m, "add_costs", description="cost of all trades")
    add_costs[...] = cost == gp.Sum(
        [i, d],
        data.unit_cost * amount[i, d] + data.fixed_cost / data.money * trade[i, d],
    )
    spend_all = gp.Equation(
        m, "spend_all", description="all money is invested or pays for the trades"
    )
    spend_all[...] = gp.Sum(i, share[i]) == 1 - cost
    count_stocks = gp.Equation(
        m, "count_stocks", description="number of stocks in the new portfolio"
    )
    count_stocks[...] = gp.Sum(i, hold[i]) == data.count
    least_share = gp.Equation(
        m, "least_share", domain=i, description="smallest share of a stock"
    )
    least_share[i] = share[i] >= data.least * hold[i]
    mark_held = gp.Equation(
        m, "mark_held", domain=i, description="stocks that the new portfolio has"
    )
    mark_held[i] = share[i] <= hold[i]

    # The return of the portfolio, if the trades cost as much as allowed.
    portfolio_return = gp.Sum(i, stock_return[i, t] * share[i]) / (1 - data.budget)
    gap_above = gp.Equation(
        m, "gap_above", domain=t, description="portfolio is better than the index"
    )
    gap_above[t] = gap[t] >= portfolio_return - index_return[t]
    gap_below = gp.Equation(
        m, "gap_below", domain=t, description="index is better than the portfolio"
    )
    gap_below[t] = gap[t] >= index_return[t] - portfolio_return

    return gp.Model(
        m,
        "track_index",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(t, gap[t]) / len(data.index),
    )


def get_shares(model: gp.Model) -> dict[int, float]:
    """Return the share of each stock in the new portfolio."""
    shares = model.container["share"].toDict()
    return {int(i): value for i, value in shares.items() if value > 1e-6}


def main(name: str = "indtrack1-0.01") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    cost = 100 * model.container["cost"].toValue()
    print(f"{name}: mean difference {model.objective_value:.5f}%, cost {cost:.3f}%")
    held = data.stocks.set_index("stock")["held"]
    for stock, share in get_shares(model).items():
        print(f"  stock {stock}: {share:.1%} instead of {held[stock]:.1%}")


if __name__ == "__main__":
    main(*sys.argv[1:])
