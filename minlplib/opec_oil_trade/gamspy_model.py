"""Oil trade of OPEC: the oil prices from 1974 to 1990 that make OPEC richest."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.opec_oil_trade.data_loader import Data, load

DAYS = 0.365  # turns millions of barrels a day into billions of barrels a year


def build_model(data: Data, goal: str = "wealth", start: float = 10) -> gp.Model:
    """Build the model for the goal "wealth" or "target price"."""
    m = gp.Container()
    first, final = data.years[0], data.years[-1]
    age = pd.Series({str(year): year - first for year in data.years})
    old = data.old_prices.loc[first - data.lag - len(data.memory) + 2 :]
    old = pd.Series({str(year): price for year, price in old.items()})

    # Sets
    t = gp.Set(
        m, "t", records=[*old.index[:-1], *age.index], description="years with a price"
    )
    planned = gp.Set(m, "planned", domain=t, records=age.index, description="years")
    known = gp.Set(
        m, "known", domain=t, records=old.index, description="years with a known price"
    )
    last = gp.Set(m, "last", domain=t, records=[str(final)], description="last year")
    n = gp.Set(m, "n", records=range(len(data.memory)), description="years that count")
    s = gp.Alias(m, "s", t)

    # Parameters
    def parameter(name: str, records: pd.Series, description: str) -> gp.Parameter:
        return gp.Parameter(m, name, domain=t, records=records, description=description)

    old_price = parameter("old_price", old, "known price")
    demand = parameter(
        "demand",
        data.first_demand * (1 + data.demand_growth) ** age,
        "demand of the world for energy",
    )
    capacity = parameter(
        "capacity",
        data.capacity.rename(str),
        "largest sales",
    )
    spending = parameter(
        "spending",
        data.first_spending * (1 + data.spending_growth) ** age,
        "money that OPEC spends",
    )
    final_value = parameter(
        "final_value",
        (1 + data.interest) ** (final - first - age),
        "value of a dollar in the last year",
    )
    target_price = parameter(
        "target_price",
        old.iloc[-1] * (1 + data.target_growth) ** age,
        "price that is to be reached",
    )
    memory = gp.Parameter(
        m,
        "memory",
        domain=n,
        records=list(enumerate(data.memory)),
        description="weight in the expected price",
    )

    # Variables
    price = gp.Variable(m, "price", domain=t, description="price of oil and energy")
    price.lo[t] = 1
    price.l[t] = start
    price.fx[known[t]] = old_price[t]
    sales = gp.Variable(m, "sales", domain=t, description="oil that OPEC sells")
    sales.lo[t] = 0
    sales.up[planned[t]] = capacity[t]
    sales.fx[str(first)] = data.first_sales
    others = gp.Variable(
        m, "others", domain=t, description="capacity of the other suppliers"
    )

    # Equations
    market = gp.Equation(
        m, "market", domain=t, description="OPEC sells what the others don't supply"
    )
    market[planned[t]] = (
        sales[t] == demand[t] - others[t] * price[t] ** data.supply_elasticity
    )
    # At the highest price, the others supply all of the growth.
    reaction = (
        data.demand_growth
        / data.highest_price**data.supply_elasticity
        / (data.highest_price - data.lowest_price)
    )
    expected_price = gp.Sum(n, memory[n] * price[t - data.lag - n.val])
    expansion = gp.Equation(
        m, "expansion", domain=t, description="a high price leads to new suppliers"
    )
    expansion[planned[t]].where[~known[t]] = others[t] == (
        others[t - 1] + reaction * demand[t - 1] * (expected_price - data.lowest_price)
    )

    # Objective
    if goal == "wealth":
        savings = final_value[t] * (
            DAYS * (1 - data.cost_share) * price[t] * sales[t] - spending[t]
        )
        left_in_ground = DAYS * (capacity[t] - sales[t]) * gp.Sum(last[s], price[s])
        objective = gp.Sum(planned[t], savings + data.ground_value * left_in_ground)
        sense = gp.Sense.MAX
    else:
        objective = gp.Sum(planned[t], gp.math.sqr(price[t] - target_price[t]))
        sense = gp.Sense.MIN

    return gp.Model(
        m,
        "opec_oil_trade",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=sense,
        objective=objective,
    )


def main() -> None:
    goal = sys.argv[1] if len(sys.argv) > 1 else "wealth"
    model = build_model(load(), goal)
    model.solve()

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimal solution found: {model.status.name}")

    unit = "billion dollars" if goal == "wealth" else "squared distance to the target"
    print(f"{model.objective_value:,.4f} {unit}")
    columns = {name: model.container[name].toDict() for name in ("price", "sales")}
    print(pd.DataFrame(columns).loc["1974":].round(2))


if __name__ == "__main__":
    main()
