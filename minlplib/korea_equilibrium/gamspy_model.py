"""General equilibrium of Korea in 1963: prices at which all markets clear."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.korea_equilibrium.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(
        m, "i", records=data.sectors.index, description="sectors and their goods"
    )
    j = gp.Alias(m, "j", i)
    k = gp.Set(m, "k", records=data.workers.index, description="kinds of labor")

    # Parameters
    def sector_parameter(name: str, description: str) -> gp.Parameter:
        return gp.Parameter(
            m, name, domain=i, records=data.sectors[name], description=description
        )

    indirect_tax = sector_parameter("indirect_tax", "tax on the output")
    government_share = sector_parameter(
        "government_share", "part of the consumption of the government"
    )
    investment_share = sector_parameter("investment_share", "part of the investment")
    tariff = sector_parameter("tariff", "tax on imports")
    index_weight = sector_parameter("index_weight", "weight in the price index")
    world_import_price = sector_parameter("world_import_price", "price of imports")
    world_export_price = sector_parameter("world_export_price", "price of exports")
    capital = sector_parameter("capital", "capital of the sector")
    productivity = sector_parameter("productivity", "scale of the production function")
    import_elasticity = sector_parameter(
        "import_elasticity", "how easily imports replace home goods"
    )
    import_weight = sector_parameter("import_weight", "weight of the imports")
    import_scale = sector_parameter("import_scale", "scale of the supply")
    export_elasticity = sector_parameter(
        "export_elasticity", "how easily producers switch to exports"
    )
    export_weight = sector_parameter("export_weight", "weight of the exports")
    export_scale = sector_parameter("export_scale", "scale of the output")
    consumption_share = gp.Parameter(
        m,
        "consumption_share",
        domain=i,
        records=data.consumption_share,
        description="part of the spending of the households",
    )
    workers = gp.Parameter(
        m,
        "workers",
        domain=k,
        records=data.workers,
        description="workers of each kind",
    )

    def table(name: str, domain: list, description: str) -> gp.Parameter:
        return gp.Parameter(
            m,
            name,
            domain=domain,
            records=getattr(data, name),
            uels_on_axes=True,
            description=description,
        )

    inputs = table("inputs", [i, j], "amount of good i for one unit of output of j")
    capital_goods = table("capital_goods", [i, j], "amount of good i in capital of j")
    labor_share = table("labor_share", [i, k], "part of the value added for labor k")
    relative_wage = table("relative_wage", [i, k], "wage compared with the average")
    works = gp.Set(m, "works", domain=[i, k], description="sector i has labor k")
    works[i, k] = labor_share[i, k] > 0

    # Variables
    # All prices are 1 in the base year. The solver starts from round numbers.
    def positive_variable(
        name: str, start: float, description: str, domain: list | None = None
    ) -> gp.Variable:
        variable = gp.Variable(m, name, domain=domain or [], description=description)
        variable.lo[...] = 0.001
        variable.l[...] = start
        return variable

    price = positive_variable("price", 1, "price of the goods at home", [i])
    home_price = positive_variable("home_price", 1, "price of goods made at home", [i])
    output_price = positive_variable("output_price", 1, "average price of output", [i])
    net_price = positive_variable("net_price", 0.5, "price without tax and inputs", [i])
    capital_price = positive_variable("capital_price", 1, "price of capital goods", [i])
    output = positive_variable("output", 500, "production", [i])
    home_sales = positive_variable("home_sales", 500, "output sold at home", [i])
    exports = positive_variable("exports", 50, "output sold abroad", [i])
    imports = positive_variable("imports", 50, "goods bought abroad", [i])
    supply = positive_variable("supply", 500, "imports and goods made at home", [i])
    employment = positive_variable("employment", 500, "workers", [i, k])
    consumption = positive_variable("consumption", 200, "goods for households", [i])
    wage = positive_variable("wage", 0.1, "average wage", [k])
    investment = positive_variable("investment", 100, "money that is invested")
    premium = gp.Variable(
        m, "premium", description="extra price of imports because money is scarce"
    )

    # Equations
    import_price = world_import_price[i] * (1 + tariff[i] + premium)

    # Prices
    home_value = gp.Equation(
        m, "home_value", domain=i, description="value of the goods at home"
    )
    home_value[i] = price[i] * supply[i] == (
        home_price[i] * home_sales[i] + import_price * imports[i]
    )
    output_value = gp.Equation(
        m, "output_value", domain=i, description="value of the output"
    )
    output_value[i] = output_price[i] * output[i] == (
        home_price[i] * home_sales[i] + world_export_price[i] * exports[i]
    )
    net_price_definition = gp.Equation(
        m, "net_price_definition", domain=i, description="what is left of the price"
    )
    net_price_definition[i] = net_price[i] == (
        (1 - indirect_tax[i]) * output_price[i] - gp.Sum(j, inputs[j, i] * price[j])
    )
    capital_price_definition = gp.Equation(
        m, "capital_price_definition", domain=i, description="price of new capital"
    )
    capital_price_definition[i] = capital_price[i] == gp.Sum(
        j, capital_goods[j, i] * price[j]
    )
    price_level = gp.Equation(
        m, "price_level", description="the average of the prices doesn't change"
    )
    price_level[...] = gp.Sum(i, index_weight[i] * price[i]) == 1

    # Production and labor
    production = gp.Equation(
        m, "production", domain=i, description="output from labor and capital"
    )
    production[i] = output[i] == (
        productivity[i]
        * capital[i] ** (1 - gp.Sum(k, labor_share[i, k]))
        * gp.Product(k.where[works[i, k]], employment[i, k] ** labor_share[i, k])
    )
    labor_demand = gp.Equation(
        m, "labor_demand", domain=[i, k], description="a worker earns what he adds"
    )
    labor_demand[i, k].where[works[i, k]] = (
        relative_wage[i, k] * wage[k] * employment[i, k]
        == labor_share[i, k] * net_price[i] * output[i]
    )
    labor_market = gp.Equation(
        m, "labor_market", domain=k, description="all workers have work"
    )
    labor_market[k] = gp.Sum(i.where[works[i, k]], employment[i, k]) == workers[k]

    # Trade
    export_power = 1 + 1 / export_elasticity[i]
    output_split = gp.Equation(
        m, "output_split", domain=i, description="possible exports and home sales"
    )
    output_split[i] = output[i] == export_scale[i] * (
        export_weight[i] * exports[i] ** export_power
        + (1 - export_weight[i]) * home_sales[i] ** export_power
    ) ** (1 / export_power)
    export_gain = world_export_price[i] / home_price[i] * (1 / export_weight[i] - 1)
    export_choice = gp.Equation(
        m, "export_choice", domain=i, description="the best split for the producers"
    )
    export_choice[i] = exports[i] == home_sales[i] * export_gain ** export_elasticity[i]

    import_power = 1 - 1 / import_elasticity[i]
    supply_mix = gp.Equation(
        m, "supply_mix", domain=i, description="imports and home goods are combined"
    )
    supply_mix[i] = supply[i] == import_scale[i] * (
        import_weight[i] * imports[i] ** import_power
        + (1 - import_weight[i]) * home_sales[i] ** import_power
    ) ** (1 / import_power)
    import_gain = home_price[i] / import_price / (1 / import_weight[i] - 1)
    import_choice = gp.Equation(
        m, "import_choice", domain=i, description="the best mix for the buyers"
    )
    import_choice[i] = imports[i] == home_sales[i] * import_gain ** import_elasticity[i]

    trade_balance = gp.Equation(
        m, "trade_balance", description="imports are paid by exports and foreign money"
    )
    trade_balance[...] = gp.Sum(i, world_import_price[i] * imports[i]) == (
        gp.Sum(i, world_export_price[i] * exports[i])
        + data.foreign_saving
        + data.foreign_loans
    )

    # Demand
    income = (
        gp.Sum(j, net_price[j] * output[j])
        + data.foreign_loans
        + premium * gp.Sum(j, world_import_price[j] * imports[j])
    )
    spending = (1 - data.saving_rate) * (1 - data.income_tax) * income
    household_demand = gp.Equation(
        m, "household_demand", domain=i, description="fixed shares of the spending"
    )
    household_demand[i] = price[i] * consumption[i] == consumption_share[i] * spending
    goods_market = gp.Equation(
        m, "goods_market", domain=i, description="all goods are used"
    )
    goods_market[i] = supply[i] == (
        gp.Sum(j, inputs[i, j] * output[j])
        + consumption[i]
        + government_share[i] * data.government_consumption
        + gp.Sum(
            j,
            capital_goods[i, j] * investment_share[j] * investment / capital_price[j],
        )
    )

    return gp.Model(m, "korea_equilibrium", equations=m.getEquations(), problem="CNS")


def consumption_index(model: gp.Model, data: Data) -> float:
    """Combine what the households buy in one number, weighted by their shares."""
    consumption = pd.Series(model.container["consumption"].toDict())
    return float((consumption**data.consumption_share).prod())


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve()

    if model.solve_status != gp.SolveStatus.NormalCompletion or model.status not in (
        gp.ModelStatus.Solved,
        gp.ModelStatus.SolvedUnique,
    ):
        sys.exit(f"No equilibrium found: {model.status.name}")

    print(f"Consumption index: {consumption_index(model, data):,.4f}")
    for name in ("price", "output", "exports", "imports"):
        for sector, value in model.container[name].toDict().items():
            print(f"{name} of {sector}: {value:,.2f}")
    for labor, value in model.container["wage"].toDict().items():
        print(f"wage of {labor}: {value:.4f}")


if __name__ == "__main__":
    main()
