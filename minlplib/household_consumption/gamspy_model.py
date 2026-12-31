"""Household consumption and work: how much a household works, spends and saves."""

import sys

import gamspy as gp

from minlplib.household_consumption.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    t = gp.Set(
        m,
        "t",
        records=range(data.periods + 1),
        description="periods, where 0 is the time before the first one",
    )
    now = gp.Set(m, "now", domain=t, description="periods of the plan")
    now[t] = ~t.first

    # Variables
    def variable(name, description, start):
        v = gp.Variable(m, name, type="positive", domain=t, description=description)
        v.l[t] = start
        return v

    consumption = variable("consumption", "goods bought in period t", 300)
    work = variable("work", "hours of work in period t", 300)
    errands = variable("errands", "hours spent on managing money in period t", 0.1)
    assets = variable("assets", "assets at the end of period t", data.first_assets)
    money = variable("money", "money at the end of period t", data.first_money)
    utility = variable("utility", "utility of period t", 1)
    work.up[t] = data.work_max
    assets.fx[t].where[t.first] = data.first_assets
    money.fx[t].where[t.first] = data.first_money
    # These limits only keep the powers and products below defined.
    consumption.lo[t] = 1
    errands.lo[t] = 0.001
    utility.lo[t] = 0.01

    # Equations
    free_time = data.hours - work[t] - errands[t]
    some_free_time = gp.Equation(
        m, "some_free_time", domain=t, description="there is some free time"
    )
    some_free_time[now[t]] = free_time >= 1

    # Consumption and free time can partly replace each other.
    utility_level = gp.Equation(
        m, "utility_level", domain=t, description="utility of goods and free time"
    )
    utility_level[now[t]] = (
        utility[t]
        == (
            data.consumption_weight * consumption[t] ** data.exponent
            + (1 - data.consumption_weight) * free_time**data.exponent
        )
        ** (1 / data.exponent)
        / 100
    )

    # A household with little money has to sell assets often, which takes time.
    money_time = gp.Equation(
        m, "money_time", domain=t, description="holding more money saves time"
    )
    needed = data.money_share * data.price * consumption[t]
    money_time[now[t]] = errands[t] * (money[t] - needed) == data.money_hours

    budget = gp.Equation(
        m, "budget", domain=t, description="income is spent or saved in period t"
    )
    income = data.wage * work[t] + data.interest * assets[t]
    budget[now[t]] = (
        assets[t] + money[t] + data.price * consumption[t]
        == assets[t - 1] + money[t - 1] + (1 - data.tax) * income + data.transfer
    )

    final_wealth = gp.Equation(
        m, "final_wealth", domain=t, description="enough is left at the end"
    )
    final_wealth[t].where[t.last] = assets[t] + money[t] == data.last_wealth

    return gp.Model(
        m,
        "household_consumption",
        equations=m.getEquations(),
        problem="NLP",
        sense="max",
        objective=gp.Product(now[t], utility[t] ** (data.discount ** (gp.Ord(t) - 2))),
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found: {model.status.name}")

    print(f"Utility: {model.objective_value:.6g}")
    consumption = model.container["consumption"].toDict()
    for period, hours in list(model.container["work"].toDict().items())[1:]:
        spent = consumption[period]
        print(f"Period {period}: {hours:.0f} hours of work, {spent:.0f} consumed")


if __name__ == "__main__":
    main()
