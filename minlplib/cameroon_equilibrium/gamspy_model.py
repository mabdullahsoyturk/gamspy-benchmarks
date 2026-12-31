"""General equilibrium of Cameroon in 1979/80: prices at which all markets clear."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.cameroon_equilibrium.data_loader import Data, calibrate, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    fitted, labor_shares = calibrate(data)
    sectors = data.sectors.join(fitted)
    workers_in_total = data.employment["workers"].groupby("labor").sum()

    # Sets
    i = gp.Set(m, "i", records=sectors.index, description="sectors and their goods")
    j = gp.Alias(m, "j", i)
    k = gp.Set(m, "k", records=data.wages.index, description="kinds of labor")

    # Parameters
    def sector_parameter(name: str, description: str) -> gp.Parameter:
        return gp.Parameter(
            m, name, domain=i, records=sectors[name], description=description
        )

    indirect_tax = sector_parameter("indirect_tax", "tax on the output")
    tariff = sector_parameter("tariff", "tax on imports")
    consumption_share = sector_parameter(
        "consumption_share", "part of the spending of the households"
    )
    investment_share = sector_parameter("investment_share", "part of the investment")
    inventory_share = sector_parameter(
        "inventory_share", "part of the output that is added to the inventory"
    )
    capital = sector_parameter("capital", "capital of the sector")
    depreciation = sector_parameter("depreciation", "part of the capital that is lost")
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
    base_exports = gp.Parameter(
        m,
        "base_exports",
        domain=i,
        records=sectors["exports"],
        description="exports in the base year",
    )
    foreign_elasticity = sector_parameter(
        "foreign_elasticity", "how foreign buyers react to the price"
    )
    traded = gp.Set(
        m,
        "traded",
        domain=i,
        records=sectors.index[sectors["imports"] > 0],
        description="sectors with imports and exports",
    )
    public = gp.Set(
        m,
        "public",
        domain=i,
        records=["public-services"],
        description="sector that the government pays",
    )
    workers = gp.Parameter(
        m,
        "workers",
        domain=k,
        records=workers_in_total,
        description="workers of each kind",
    )

    def table(name: str, records: pd.DataFrame, description: str) -> gp.Parameter:
        return gp.Parameter(
            m,
            name,
            domain=[i, j],
            records=records,
            uels_on_axes=True,
            description=description,
        )

    inputs = table("inputs", data.inputs, "amount of good i for one unit of j")
    capital_goods = table(
        "capital_goods", data.capital_goods, "amount of good i in capital of j"
    )
    works = gp.Set(
        m,
        "works",
        domain=[i, k],
        records=list(data.employment.index),
        description="sector i has labor k",
    )
    labor_share = gp.Parameter(
        m,
        "labor_share",
        domain=[i, k],
        records=labor_shares,
        description="part of the value added for labor k",
    )
    relative_wage = gp.Parameter(
        m,
        "relative_wage",
        domain=[i, k],
        records=data.employment["relative_wage"],
        description="wage compared with the average",
    )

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
    output = positive_variable("output", 100, "production", [i])
    home_sales = positive_variable("home_sales", 100, "output sold at home", [i])
    exports = positive_variable("exports", 10, "output sold abroad", [i])
    imports = positive_variable("imports", 10, "goods bought abroad", [i])
    supply = positive_variable("supply", 100, "imports and goods made at home", [i])
    employment = positive_variable("employment", 10, "workers", [i, k])
    consumption = positive_variable("consumption", 50, "goods for households", [i])
    wage = positive_variable("wage", 1, "average wage", [k])
    investment = positive_variable("investment", 100, "money that is invested")
    export_price = positive_variable("export_price", 1, "price of exports", [i])
    for trade in (exports, imports):
        trade.fx[i].where[~traded[i]] = 0

    # Equations
    # Prices
    home_value = gp.Equation(
        m, "home_value", domain=i, description="value of the goods at home"
    )
    home_value[i] = price[i] * supply[i] == (
        home_price[i] * home_sales[i] + imports[i].where[traded[i]]
    )
    output_value = gp.Equation(
        m, "output_value", domain=i, description="value of the output"
    )
    output_value[i] = output_price[i] * output[i] == (
        home_price[i] * home_sales[i] + (export_price[i] * exports[i]).where[traded[i]]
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
    output_split[i].where[traded[i]] = output[i] == export_scale[i] * (
        export_weight[i] * exports[i] ** export_power
        + (1 - export_weight[i]) * home_sales[i] ** export_power
    ) ** (1 / export_power)
    export_gain = export_price[i] / home_price[i] * (1 / export_weight[i] - 1)
    export_choice = gp.Equation(
        m, "export_choice", domain=i, description="the best split for the producers"
    )
    export_choice[i].where[traded[i]] = (
        exports[i] == home_sales[i] * export_gain ** export_elasticity[i]
    )

    import_power = 1 - 1 / import_elasticity[i]
    supply_mix = gp.Equation(
        m, "supply_mix", domain=i, description="imports and home goods are combined"
    )
    supply_mix[i].where[traded[i]] = supply[i] == import_scale[i] * (
        import_weight[i] * imports[i] ** import_power
        + (1 - import_weight[i]) * home_sales[i] ** import_power
    ) ** (1 / import_power)
    import_gain = home_price[i] / (1 / import_weight[i] - 1)
    import_choice = gp.Equation(
        m, "import_choice", domain=i, description="the best mix for the buyers"
    )
    import_choice[i].where[traded[i]] = (
        imports[i] == home_sales[i] * import_gain ** import_elasticity[i]
    )

    only_home_sales = gp.Equation(
        m, "only_home_sales", domain=i, description="output without exports"
    )
    only_home_sales[i].where[~traded[i]] = output[i] == home_sales[i]
    only_home_goods = gp.Equation(
        m, "only_home_goods", domain=i, description="supply without imports"
    )
    only_home_goods[i].where[~traded[i]] = supply[i] == home_sales[i]
    foreign_demand = gp.Equation(
        m, "foreign_demand", domain=i, description="exports fall with their price"
    )
    foreign_demand[i].where[traded[i]] = exports[i] == (
        base_exports[i] / export_price[i] ** foreign_elasticity[i]
    )

    # Income and saving
    worn_out = gp.Sum(j, depreciation[j] * capital_price[j] * capital[j])
    income = gp.Sum(j, net_price[j] * output[j]) - worn_out
    # The value of the imports includes the tariff.
    taxes = gp.Sum(j, indirect_tax[j] * output_price[j] * output[j]) + gp.Sum(
        traded[j], tariff[j] / (1 + tariff[j]) * imports[j]
    )
    public_spending = gp.Sum(public[j], price[j] * data.public_consumption)
    saving = gp.Equation(
        m, "saving", description="all savings and replacements are invested"
    )
    saving[...] = investment == (
        data.saving_rate * income
        + taxes
        - public_spending
        + worn_out
        + data.foreign_saving
    )

    # Demand
    new_capital = investment - gp.Sum(j, inventory_share[j] * price[j] * output[j])
    capital_mix = gp.Sum(
        j, capital_goods[i, j] * investment_share[j] / capital_price[j]
    )
    spending = (1 - data.saving_rate) * income
    household_demand = gp.Equation(
        m, "household_demand", domain=i, description="fixed shares of the spending"
    )
    household_demand[i].where[consumption_share[i] > 0] = (
        price[i] * consumption[i] == consumption_share[i] * spending
    )
    goods_market = gp.Equation(
        m, "goods_market", domain=i, description="all goods are used"
    )
    goods_market[i] = supply[i] == (
        gp.Sum(j, inputs[i, j] * output[j])
        + consumption[i].where[consumption_share[i] > 0]
        + gp.Number(data.public_consumption).where[public[i]]
        + inventory_share[i] * output[i]
        + capital_mix * new_capital
    )

    return gp.Model(
        m, "cameroon_equilibrium", equations=m.getEquations(), problem="CNS"
    )


def consumption_index(model: gp.Model, data: Data) -> float:
    """Combine what the households buy in one number, weighted by their shares."""
    consumption = pd.Series(model.container["consumption"].toDict())
    return float((consumption ** data.sectors["consumption_share"]).prod())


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
