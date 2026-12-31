"""Optimal economic growth: how much of its output a country should invest."""

import sys

import gamspy as gp

from minlplib.optimal_economic_growth.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    t = gp.Set(m, "t", records=data.years, description="years")

    # Parameters
    def of_year(name, records, description):
        return gp.Parameter(m, name, domain=t, records=records, description=description)

    productivity = of_year(
        "productivity", data.productivity, "output of one unit of capital in year t"
    )
    most_investment = of_year(
        "most_investment", data.most_investment, "most investment in year t"
    )
    weight = of_year("weight", data.weight, "weight of the utility of year t")

    # Variables
    capital = gp.Variable(
        m, "capital", domain=t, description="capital at the start of year t"
    )
    consumption = gp.Variable(
        m, "consumption", domain=t, description="output that is consumed in year t"
    )
    investment = gp.Variable(
        m, "investment", domain=t, description="output that becomes capital in year t"
    )
    capital.lo[t] = 0.1  # the production function is infinitely steep at 0
    capital.lo[t].where[t.last] = data.last_capital
    capital.fx[t].where[t.first] = data.first_capital
    capital.l[t] = data.first_capital
    consumption.lo[t] = data.least_consumption
    consumption.l[t] = data.least_consumption
    investment.lo[t] = data.least_investment
    investment.up[t] = most_investment[t]

    # Equations
    output = gp.Equation(
        m, "output", domain=t, description="output is consumed or invested"
    )
    output[t].where[~t.last] = (
        consumption[t] + investment[t]
        <= productivity[t] * capital[t] ** data.capital_exponent
    )

    next_capital = gp.Equation(
        m, "next_capital", domain=t, description="investment adds to the capital"
    )
    next_capital[t].where[~t.last] = (
        capital[t + 1] == (1 - data.depreciation) * capital[t] + investment[t]
    )

    last_growth = gp.Equation(
        m, "last_growth", domain=t, description="the capital still grows at the end"
    )
    last_growth[t].where[t.last] = capital[t] >= data.last_growth * capital[t - 1]

    if data.utility_exponent == 0:
        utility = gp.math.log(consumption[t])
    else:
        utility = consumption[t] ** data.utility_exponent / data.utility_exponent
    return gp.Model(
        m,
        "optimal_economic_growth",
        equations=[output, next_capital, last_growth],
        problem="NLP",
        sense="max",
        objective=gp.Sum(t.where[~t.last], weight[t] * utility),
    )


def main(name: str = "ramsey") -> None:
    model = build_model(load(name))
    model.solve()

    # The model is convex, so every local optimum is also a global one.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {name}: {model.status.name}")

    print(f"{name}: utility {model.objective_value:.6g}")
    consumption = list(model.container["consumption"].toDict().values())[:-1]
    print(f"Consumption grows from {consumption[0]:.3g} to {consumption[-1]:.3g}")


if __name__ == "__main__":
    main(*sys.argv[1:])
