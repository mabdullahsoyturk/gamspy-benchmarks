"""Energy and economy of the USA: how much to consume, invest and use as energy."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.usa_energy_economy.data_loader import BASE_YEAR, Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    years = pd.Series(data.years, index=[str(year) for year in data.years])
    age = years - BASE_YEAR
    length = data.years[1] - data.years[0]
    left = data.remaining**length  # part of the old capital left after a period

    # The output of the base year pays for consumption, investment and energy.
    power = 1 - 1 / data.elasticity
    base_energy_cost = (
        data.electricity_price * data.electricity
        + data.other_energy_price * data.other_energy
    ) / 1000
    base_output = data.consumption + data.investment + base_energy_cost

    # The production function gives the output of the base year, and another unit of
    # other energy is worth its reference price.
    energy = data.electricity**data.electricity_share * data.other_energy ** (
        1 - data.electricity_share
    )
    energy_weight = (
        data.reference_price
        / 1000
        * base_output ** (power - 1)
        * data.other_energy
        / ((1 - data.electricity_share) * energy**power)
    )
    capital_weight = (base_output**power - energy_weight * energy**power) / (
        data.capital ** (power * data.capital_share)
    )

    # Investments grow during a period, and older ones lose value.
    investment_effect = sum(
        data.remaining**year * (1 + data.labor_growth) ** (length - 1 - year)
        for year in range(length)
    )

    # Labor grows at a fixed rate. New labor is what isn't tied to the old capital.
    labor = (1 + data.labor_growth) ** age
    new_labor = labor - left * labor.shift(1)
    # The last year stands for all years after it.
    weight = data.discount**age
    weight.iloc[-1] /= 1 - data.discount

    # Sets
    t = gp.Set(m, "t", records=years.index, description="base year and periods")
    later = gp.Set(
        m,
        "later",
        domain=t,
        records=years.index[1:],
        description="periods after the base year",
    )
    last = gp.Set(
        m, "last", domain=t, records=years.index[-1:], description="last period"
    )

    # Parameters
    def parameter(name: str, records: pd.Series, description: str) -> gp.Parameter:
        return gp.Parameter(m, name, domain=t, records=records, description=description)

    labor = parameter("labor", labor, "labor compared with the base year")
    new_labor = parameter("new_labor", new_labor.iloc[1:], "labor for new capacity")
    weight = parameter("weight", weight.iloc[1:], "weight of the consumption")
    electricity_price = parameter(
        "electricity_price",
        data.electricity_price * (1 + data.electricity_price_growth) ** age,
        "price of electricity",
    )
    other_energy_price = parameter(
        "other_energy_price",
        data.other_energy_price * (1 + data.other_energy_price_growth) ** age,
        "price of other energy",
    )

    # Variables
    def variable(name: str, base: float, description: str) -> gp.Variable:
        """Create an amount that is known in the base year and can't drop below that."""
        x = gp.Variable(m, name, domain=t, description=description)
        x.lo[t] = base
        x.fx[t].where[~later[t]] = base
        x.l[t] = base * labor[t]
        return x

    def new_variable(name: str, base: float, description: str) -> gp.Variable:
        """Create a new amount with its smallest value."""
        x = gp.Variable(m, name, domain=t, description=description)
        x.lo[later[t]] = data.smallest_growth * base * new_labor[t]
        x.l[later[t]] = base * new_labor[t]
        return x

    capital = variable("capital", data.capital, "capital")
    output = variable("output", base_output, "production")
    electricity = variable("electricity", data.electricity, "use of electricity")
    other_energy = variable("other_energy", data.other_energy, "use of other energy")
    consumption = variable("consumption", data.consumption, "goods for consumption")
    investment = variable("investment", data.investment, "goods for investment")
    new_capital = gp.Variable(m, "new_capital", domain=t, description="new capital")
    new_capital.lo[t] = data.smallest_growth * data.investment * investment_effect
    new_output = new_variable("new_output", base_output, "production with new capital")
    new_electricity = new_variable(
        "new_electricity", data.electricity, "electricity for new capital"
    )
    new_other_energy = new_variable(
        "new_other_energy", data.other_energy, "other energy for new capital"
    )

    # Equations
    invest = gp.Equation(
        m, "invest", domain=t, description="investments are the capital of later"
    )
    invest[later[t]] = new_capital[t] == investment_effect * investment[t - 1]

    def add_stock(name: str, stock: gp.Variable, new: gp.Variable) -> None:
        """Keep a part of the old amount and add the new one."""
        balance = gp.Equation(m, name, domain=t, description="old and new amount")
        balance[later[t]] = stock[t] == left * stock[t - 1] + new[t]

    add_stock("capital_balance", capital, new_capital)
    add_stock("output_balance", output, new_output)
    add_stock("electricity_balance", electricity, new_electricity)
    add_stock("other_energy_balance", other_energy, new_other_energy)

    production = gp.Equation(
        m, "production", domain=t, description="output from capital, labor and energy"
    )
    a, b = data.capital_share, data.electricity_share
    production[later[t]] = new_output[t] == (
        capital_weight * (new_capital[t] ** a * new_labor[t] ** (1 - a)) ** power
        + energy_weight
        * (new_electricity[t] ** b * new_other_energy[t] ** (1 - b)) ** power
    ) ** (1 / power)

    energy_cost = (
        electricity_price[t] * electricity[t] + other_energy_price[t] * other_energy[t]
    ) / 1000
    use = gp.Equation(m, "use", domain=t, description="what the output is used for")
    use[later[t]] = output[t] == consumption[t] + investment[t] + energy_cost

    keep_growing = gp.Equation(
        m, "keep_growing", domain=t, description="the capital also grows after the end"
    )
    keep_growing[last[t]] = (
        investment[t] >= (data.labor_growth + 1 - data.remaining) * capital[t]
    )

    utility = gp.Sum(later[t], weight[t] * gp.math.log(consumption[t]))
    return gp.Model(
        m,
        "usa_energy_economy",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MAX,
        objective=utility,
    )


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve()

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimal solution found: {model.status.name}")

    print(f"Utility: {model.objective_value:.6f}")
    names = ["output", "consumption", "investment", "electricity", "other_energy"]
    columns = {name: model.container[name].toDict() for name in names}
    print(pd.DataFrame(columns).round(3))


if __name__ == "__main__":
    main()
