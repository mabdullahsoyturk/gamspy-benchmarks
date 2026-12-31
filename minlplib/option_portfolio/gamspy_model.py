"""Option portfolio: rates and volatilities that give a portfolio its lowest value."""

import sys

import gamspy as gp

from minlplib.option_portfolio.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    dates, contracts = data.dates, data.contracts

    # Sets
    t = gp.Set(m, "t", records=dates.index, description="dates")
    k = gp.Set(m, "k", records=contracts.index, description="contracts")

    def contract_set(name: str) -> gp.Set:
        chosen = contracts[contracts["type"] == name]
        return gp.Set(
            m,
            f"{name}s",
            domain=[t, k],
            records=list(zip(chosen["date"], chosen.index, strict=True)),
            description=f"{name} contracts of a date",
        )

    futures, calls, puts = map(contract_set, ["future", "call", "put"])

    # Parameters
    years = gp.Parameter(
        m, "years", domain=t, records=dates["years"], description="time until the date"
    )
    spot_price = gp.Parameter(
        m,
        "spot_price",
        domain=t,
        records=dates["spot_price"],
        description="price of the issue today",
    )
    strike = gp.Parameter(
        m,
        "strike",
        domain=k,
        records=contracts["strike"],
        description="price that an option guarantees",
    )
    units = gp.Parameter(
        m,
        "units",
        domain=k,
        records=contracts["units"],
        description="units in the portfolio, negative if they were sold",
    )
    price = gp.Parameter(
        m,
        "price",
        domain=k,
        records=contracts["price"],
        description="agreed price of a future",
    )

    # Variables
    rate = gp.Variable(m, "rate", domain=t, description="interest rate")
    volatility = gp.Variable(
        m, "volatility", domain=t, description="how much the price moves"
    )
    for variable, name in ((rate, "rate"), (volatility, "volatility")):
        low, high = dates[f"lowest_{name}"], dates[f"highest_{name}"]
        for bound, values in (("lo", low), ("up", high), ("l", (low + high) / 2)):
            start = gp.Parameter(m, f"{name}_{bound}", domain=t, records=values)
            getattr(variable, bound)[t] = start[t]

    # Value of the contracts (formula of Black)
    future_price = spot_price[t] * gp.math.exp(rate[t] * years[t])
    discount = gp.math.exp(-rate[t] * years[t])
    spread = volatility[t] * gp.math.sqrt(years[t])
    d1 = gp.math.log(future_price / strike[k]) / spread + spread / 2
    d2 = d1 - spread
    call_value = discount * (
        future_price * gp.math.errorf(d1) - strike[k] * gp.math.errorf(d2)
    )
    put_value = discount * (
        strike[k] * gp.math.errorf(-d2) - future_price * gp.math.errorf(-d1)
    )
    portfolio_value = (
        gp.Sum(futures[t, k], units[k] * (future_price - price[k]))
        + gp.Sum(calls[t, k], units[k] * call_value)
        + gp.Sum(puts[t, k], units[k] * put_value)
    )

    return gp.Model(
        m,
        "option_portfolio",
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=portfolio_value,
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimal solution found: {model.status.name}")

    print(f"Lowest value of the portfolio: {model.objective_value:,.2f}")
    volatility = model.container["volatility"].toDict()
    for date, rate in model.container["rate"].toDict().items():
        print(f"{date}: rate {rate:.4f}, volatility {volatility[date]:.4f}")


if __name__ == "__main__":
    main()
