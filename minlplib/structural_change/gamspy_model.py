"""Structural change: how a developing economy can let its people consume the most."""

import sys

import gamspy as gp

from minlplib.structural_change.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.sectors.index, description="sectors and goods")
    j = gp.Alias(m, "j", i)
    t = gp.Set(
        m, "t", domain=i, records=data.trade.index, description="goods with trade"
    )

    # Parameters
    def of_sector(name, column, description):
        records = data.sectors[column]
        return gp.Parameter(m, name, domain=i, records=records, description=description)

    def of_trade(name, column, description):
        records = data.trade[column]
        return gp.Parameter(m, name, domain=i, records=records, description=description)

    inputs = gp.Parameter(
        m,
        "inputs",
        domain=[i, j],
        records=data.inputs,
        uels_on_axes=True,
        description="units of good i used to make a unit of good j",
    )
    base_demand = of_sector("base_demand", "base demand", "demand in the base year")
    elasticity = of_sector("elasticity", "price elasticity", "price elasticity")
    substitution = of_sector(
        "substitution", "substitution", "how easily capital replaces labor"
    )
    weight = of_sector("weight", "capital weight", "weight of capital in production")
    efficiency = of_sector("efficiency", "efficiency", "efficiency of production")
    import_cost = of_trade("import_cost", "import cost", "cost of the first import")
    import_slope = of_trade(
        "import_slope", "import cost increase", "increase for each import"
    )
    export_revenue = of_trade(
        "export_revenue", "export revenue", "revenue of the first export"
    )
    export_slope = of_trade(
        "export_slope", "export revenue decrease", "decrease for each export"
    )

    # Variables
    def variable(name, description, lower=0.0, start=0.0):
        v = gp.Variable(m, name, domain=i, description=description)
        v.lo[...] = lower
        v.l[...] = start
        return v

    output = variable("output", "production of good i", start=200)
    consumption = variable("consumption", "consumption of good i", start=250)
    price = variable("price", "price of good i", lower=0.01, start=3)
    exports = variable("exports", "exports of good i")
    imports = variable("imports", "imports of good i")
    labor = variable("labor", "labor used for a unit of good i", start=0.3)
    capital = variable("capital", "capital used for a unit of good i", start=0.3)
    # A unit of labor costs 1, so the price of capital is relative to that of labor.
    capital_price = gp.Variable(m, "capital_price", description="price of capital")
    capital_price.lo[...] = 0.01
    capital_price.up[...] = data.capital_price_limit
    capital_price.l[...] = 1
    price_scale = gp.Variable(
        m, "price_scale", description="converts prices to those of the base year"
    )
    price_scale.lo[...] = 0.01
    price_scale.l[...] = 0.3

    # Equations
    def equation(name, description, domain=None):
        return gp.Equation(m, name, domain=domain, description=description)

    enough_goods = equation(
        "enough_goods", "goods are consumed, used up or exported", domain=i
    )
    enough_goods[i] = (
        output[i] + imports[i].where[t[i]]
        >= consumption[i] + gp.Sum(j, inputs[i, j] * output[j]) + exports[i].where[t[i]]
    )

    demand = equation("demand", "people consume less of an expensive good", domain=i)
    demand[i] = (
        consumption[i] == base_demand[i] * (price_scale * price[i]) ** elasticity[i]
    )

    # Imports get more expensive and exports earn less the more of them there are.
    trade_balance = equation("trade_balance", "exports pay for the imports")
    trade_balance[...] = (
        gp.Sum(t, (import_cost[t] + import_slope[t] * imports[t]) * imports[t])
        <= gp.Sum(t, (export_revenue[t] - export_slope[t] * exports[t]) * exports[t])
        + data.trade_deficit
    )

    labor_supply = equation("labor_supply", "there is enough labor")
    labor_supply[...] = gp.Sum(i, labor[i] * output[i]) <= data.labor

    capital_supply = equation("capital_supply", "all capital is used")
    capital_supply[...] = gp.Sum(i, capital[i] * output[i]) == data.capital

    # Each sector uses the cheapest mix of capital and labor. Its production function
    # has a constant elasticity of substitution.
    exponent = 1 / substitution[i] - 1
    capital_per_labor = (weight[i] / (1 - weight[i]) / capital_price) ** substitution[i]
    capital_mix = equation(
        "capital_mix", "capital for each unit of labor is the cheapest", domain=i
    )
    capital_mix[i] = capital[i] == capital_per_labor * labor[i]

    production = equation("production", "capital and labor make one unit", domain=i)
    production[i] = labor[i] * efficiency[i] == (
        weight[i] * capital_per_labor ** (-exponent) + 1 - weight[i]
    ) ** (1 / exponent)

    pricing = equation(
        "pricing", "the price of a good is what it costs to make it", domain=i
    )
    pricing[i] = (
        price[i]
        == gp.Sum(j, inputs[j, i] * price[j]) + capital_price * capital[i] + labor[i]
    )

    return gp.Model(
        m,
        "structural_change",
        equations=m.getEquations(),
        problem="NLP",
        sense="max",
        objective=gp.Sum(i, consumption[i]),
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found: {model.status.name}")

    print(f"Total consumption: {model.objective_value:.6g}")
    output = model.container["output"].toDict()
    for sector, consumed in model.container["consumption"].toDict().items():
        print(f"{sector}: {output[sector]:.1f} produced, {consumed:.1f} consumed")


if __name__ == "__main__":
    main()
