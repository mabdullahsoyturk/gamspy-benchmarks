"""General equilibrium of India in 1973/74: prices at which all markets clear."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.india_equilibrium.data_loader import Data, calibrate, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    stages, amounts = calibrate(data)
    sectors = data.sectors.join(amounts)
    stage_names = stages.index.unique(0)

    # Sets
    i = gp.Set(
        m, "i", records=data.sectors.index, description="sectors and their goods"
    )
    j = gp.Alias(m, "j", i)
    r = gp.Set(m, "r", records=data.regions.index, description="regions")
    q = gp.Alias(m, "q", r)
    n = gp.Set(m, "n", records=stage_names, description="stages of the production")
    located = gp.Set(
        m,
        "located",
        domain=[i, r],
        records=[
            (sector, "rural" if sector == "agriculture" else "urban")
            for sector in data.sectors.index
        ],
        description="region of the sector",
    )
    capital_goods = gp.Set(
        m,
        "capital_goods",
        domain=i,
        records=["capital-goods"],
        description="goods that differ from the imported ones",
    )
    infrastructure = gp.Set(
        m,
        "infrastructure",
        domain=i,
        records=["infrastructure"],
        description="sector that provides the infrastructure",
    )
    services = gp.Set(
        m,
        "services",
        domain=i,
        records=["services"],
        description="sector that trades the goods",
    )
    employs_owners = gp.Set(
        m,
        "employs_owners",
        domain=i,
        records=data.base_year.index[data.base_year["self_employed"] > 0],
        description="sectors with self-employed people",
    )
    agriculture = gp.Set(
        m,
        "agriculture",
        domain=i,
        records=["agriculture"],
        description="sector with its own workers",
    )

    # Parameters
    def parameter(
        name: str, domain: gp.Set | list, records: object, description: str
    ) -> gp.Parameter:
        return gp.Parameter(
            m,
            name,
            domain=domain,
            records=records,
            uels_on_axes=isinstance(records, pd.DataFrame),
            description=description,
        )

    weight = parameter("weight", [n, i], stages["weight"], "of the first input")
    scale = parameter("scale", [n, i], stages["scale"], "scale of the stage")
    elasticity = parameter(
        "elasticity", [n, i], stages["elasticity"], "how easily inputs are replaced"
    )
    two_inputs = gp.Set(
        m, "two_inputs", domain=[n, i], description="stages that combine two inputs"
    )
    two_inputs[n, i] = (weight[n, i] > 0) & (weight[n, i] < 1)
    old_amount = parameter(
        "old_amount", [n, i], stages["old_amount"], "amount in the base year"
    )
    base = data.base_year
    capital = parameter("capital", i, base["capital"], "capital and land")
    infrastructure_use = parameter(
        "infrastructure_use", i, base["infrastructure"], "use of infrastructure"
    )
    old_wage_workers = parameter(
        "old_wage_workers", i, base["wage_workers"], "people with a wage before"
    )
    old_self_employed = parameter(
        "old_self_employed", i, base["self_employed"], "self-employed people before"
    )
    old_exports = parameter("old_exports", i, base["exports"], "old exports")
    old_imports = parameter("old_imports", i, base["imports"], "old imports")
    home_inputs = parameter(
        "home_inputs", [i, j], data.home_inputs, "good i in the home inputs of j"
    )
    imported_inputs = parameter(
        "imported_inputs", [i, j], data.imported_inputs, "the same for imported inputs"
    )
    home_input_tax = parameter(
        "home_input_tax", i, sectors["home_input_tax"], "tax on home inputs"
    )
    imported_input_tax = parameter(
        "imported_input_tax", i, sectors["imported_input_tax"], "tax on imported inputs"
    )
    consumption_tax = parameter(
        "consumption_tax", i, sectors["consumption_tax"], "tax on final goods"
    )
    import_tax = parameter("import_tax", i, sectors["import_tax"], "tax on imports")
    home_margin = parameter(
        "home_margin", i, sectors["home_margin"], "trade margin at home"
    )
    export_margin = parameter(
        "export_margin", i, sectors["export_margin"], "trade margin on exports"
    )
    import_margin = parameter(
        "import_margin", i, sectors["import_margin"], "trade margin on imports"
    )
    export_elasticity = parameter(
        "export_elasticity", i, sectors["export_elasticity"], "reaction to the price"
    )
    investment_share = parameter(
        "investment_share", i, sectors["investment_share"], "part of the investment"
    )
    inventory_share = parameter(
        "inventory_share", i, sectors["inventory_share"], "part that is stored"
    )
    public_consumption = parameter(
        "public_consumption", i, sectors["public_consumption"], "use by the government"
    )
    old_value_added_price = parameter(
        "old_value_added_price", i, sectors["old_value_added_price"], "old price"
    )
    old_value_added = parameter(
        "old_value_added", i, sectors["old_value_added"], "old value added"
    )
    old_consumer_price = parameter(
        "old_consumer_price", i, sectors["old_consumer_price"], "old consumer price"
    )
    # The real income counts capital and infrastructure at their old prices. The income
    # from the capital of the infrastructure sector is saved.
    fixed_income = parameter(
        "fixed_income",
        i,
        sectors["old_capital_return"]
        * base["capital"]
        * (1 - data.profit_tax)
        * (base.index != "infrastructure")
        + sectors["old_infrastructure_price"] * base["infrastructure"],
        "real income from capital and infrastructure",
    )
    income_tax = parameter("income_tax", i, data.income_tax, "tax on wages")
    income_share = parameter(
        "income_share", [i, r], data.income_share, "part of the income for a region"
    )
    spending_share = parameter(
        "spending_share", [i, r], data.spending_share, "part of the remaining money"
    )
    basic_need = parameter(
        "basic_need", [i, r], data.basic_need, "what a person buys first"
    )
    regions = data.regions
    people = parameter("people", r, regions["people"], "people in the region")
    worker_wage = parameter("worker_wage", r, regions["wage"], "wage of workers")
    old_owner_wage = parameter(
        "old_owner_wage", r, regions["old_self_employed_wage"], "old income of an owner"
    )
    spending_level = parameter(
        "spending_level", r, regions["spending_level"], "level of the spending"
    )
    spending_exponent = parameter(
        "spending_exponent", r, regions["spending_exponent"], "growth of the spending"
    )
    transfer_share = parameter(
        "transfer_share", r, regions["transfer_share"], "part of the transfers"
    )

    # Variables. The solver starts from the base year or, where it isn't known, from
    # round numbers.
    def positive_variable(
        name: str, start: float, description: str, domain: list | None = None
    ) -> gp.Variable:
        variable = gp.Variable(m, name, domain=domain or [], description=description)
        variable.lo[...] = 0.001
        variable.l[...] = start
        return variable

    amount = positive_variable("amount", 1000, "amount after each stage", [n, i])
    amount.l[n, i].where[old_amount[n, i] > 0] = old_amount[n, i]
    price = positive_variable("price", 1, "price after each stage", [n, i])
    self_employed = positive_variable("self_employed", 5, "self-employed people", [i])
    wage_workers = positive_variable("wage_workers", 5, "people with a wage", [i])
    wage_workers.l[i] = old_wage_workers[i]
    self_employed.l[i].where[employs_owners[i]] = old_self_employed[i]
    owner_wage = positive_variable("owner_wage", 10, "income of the self-employed", [r])
    capital_return = positive_variable("capital_return", 0.1, "return on capital", [i])
    home_use = positive_variable("home_use", 500, "home inputs", [i])
    imported_use = positive_variable("imported_use", 10, "imported inputs", [i])
    rent = positive_variable("rent", 1, "price of the infrastructure", [i])
    capital_imports = positive_variable("capital_imports", 50, "imports", [i])
    exports = positive_variable("exports", 50, "goods sold abroad", [i])
    trade_services = positive_variable("trade_services", 500, "services for trade")
    investment = positive_variable("investment", 1000, "goods for investment")
    consumer_price = positive_variable("consumer_price", 1, "price for buyers", [i])
    real_income = positive_variable("real_income", 10, "income of a person", [r])
    consumption = gp.Variable(
        m, "consumption", domain=[i, r], description="goods for households"
    )
    consumption.lo[i, r] = people[r] * basic_need[i, r] + 0.1
    consumption.l[i, r] = consumption.lo[i, r] + 100

    # Prices and wages that follow from the variables
    market_price = price["supply", i]
    home_use_price = gp.Sum(
        j, home_inputs[j, i] * price["supply", j] * (1 + home_input_tax[j])
    )
    imported_use_price = gp.Sum(
        j, imported_inputs[j, i] * (1 + import_margin[j] + imported_input_tax[j])
    )
    local_wage = gp.Sum(located[i, q], worker_wage[q])
    local_owner_wage = gp.Sum(located[i, q], owner_wage[q])

    # Production
    def add_stage(stage: str, first: tuple, second: tuple) -> None:
        """Combine two inputs, given as (amount, price), that replace each other."""
        first_amount, first_price = first
        second_amount, second_price = second
        share = weight[stage, i]
        power = 1 - 1 / elasticity[stage, i]
        gain = second_price / first_price * share / (1 - share)
        value = gp.Equation(
            m, f"{stage}_value", domain=i, description="value of both inputs"
        )
        value[i].where[two_inputs[stage, i]] = price[stage, i] * amount[stage, i] == (
            first_price * first_amount + second_price * second_amount
        )
        production = gp.Equation(
            m, f"{stage}_production", domain=i, description="amount from both inputs"
        )
        mix = share * first_amount**power + (1 - share) * second_amount**power
        production[i].where[two_inputs[stage, i]] = amount[stage, i] == scale[
            stage, i
        ] * mix ** (1 / power)
        choice = gp.Equation(
            m, f"{stage}_choice", domain=i, description="inputs with the lowest cost"
        )
        choice[i].where[two_inputs[stage, i]] = (
            first_amount == second_amount * gain ** elasticity[stage, i]
        )

    add_stage(
        "ownership",
        (capital[i], capital_return[i]),
        (self_employed[i], local_owner_wage),
    )
    add_stage(
        "value_added",
        (amount["ownership", i], price["ownership", i]),
        (wage_workers[i], local_wage),
    )
    add_stage(
        "inputs",
        (home_use[i], home_use_price),
        (imported_use[i], imported_use_price),
    )
    add_stage(
        "product",
        (amount["value_added", i], price["value_added", i]),
        (amount["inputs", i], price["inputs", i]),
    )
    add_stage(
        "output",
        (amount["product", i], price["product", i]),
        (infrastructure_use[i], rent[i]),
    )
    add_stage(
        "supply",
        (amount["output", i], price["output", i]),
        (capital_imports[i], 1 + import_margin[i] + import_tax[i]),
    )

    only_capital = gp.Equation(
        m, "only_capital", domain=i, description="no self-employed people"
    )
    only_capital[i].where[~employs_owners[i]] = (
        amount["ownership", i] == scale["ownership", i] * capital[i]
    )
    only_capital_value = gp.Equation(
        m, "only_capital_value", domain=i, description="all income is from capital"
    )
    only_capital_value[i].where[~employs_owners[i]] = (
        price["ownership", i] * amount["ownership", i] == capital_return[i] * capital[i]
    )
    same_goods = gp.Equation(
        m, "same_goods", domain=i, description="imports are like home goods"
    )
    same_goods[i].where[~capital_goods[i]] = (
        amount["supply", i] == amount["output", i] + old_imports[i]
    )
    same_price = gp.Equation(
        m, "same_price", domain=i, description="imports cost as much as home goods"
    )
    same_price[i].where[~capital_goods[i]] = price["supply", i] == price["output", i]

    # Labor
    self_employed.fx[agriculture[i]] = old_self_employed[i]
    labor_market = gp.Equation(
        m, "labor_market", description="everyone outside agriculture has work"
    )
    labor_market[...] = gp.Sum(
        i.where[~agriculture[i]],
        wage_workers[i] + self_employed[i].where[employs_owners[i]],
    ) == gp.Sum(i.where[~agriculture[i]], old_wage_workers[i] + old_self_employed[i])

    # Households
    consumer_price_definition = gp.Equation(
        m, "consumer_price_definition", domain=i, description="with tax and margin"
    )
    consumer_price_definition[i] = consumer_price[i] == (
        market_price * (1 + consumption_tax[i] + home_margin[i])
    )
    income = gp.Equation(
        m, "income", domain=r, description="income at the wages and prices of old"
    )
    earned = (
        local_wage * wage_workers[i]
        + (gp.Sum(located[i, q], old_owner_wage[q]) * self_employed[i]).where[
            employs_owners[i]
        ]
    )
    income[r] = people[r] * real_income[r] == (
        gp.Sum(
            i,
            income_share[i, r] * ((1 - income_tax[i]) * earned + fixed_income[i]),
        )
        + transfer_share[r] * (data.government_transfers + data.foreign_transfers)
    )
    demand = gp.Equation(
        m, "demand", domain=[i, r], description="basic needs, then fixed shares"
    )
    spending = gp.math.exp(spending_level[r]) * real_income[r] ** spending_exponent[r]
    remaining = spending - gp.Sum(j, old_consumer_price[j] * basic_need[j, r])
    price_rise = gp.Product(
        j, (consumer_price[j] / old_consumer_price[j]) ** spending_share[j, r]
    )
    demand[i, r] = consumer_price[i] * consumption[i, r] == people[r] * (
        consumer_price[i] * basic_need[i, r]
        + spending_share[i, r] * remaining * price_rise
    )

    # Trade
    foreign_demand = gp.Equation(
        m, "foreign_demand", domain=i, description="exports fall with their price"
    )
    foreign_demand[i].where[old_exports[i] > 0] = (
        exports[i] == old_exports[i] / market_price ** export_elasticity[i]
    )
    investment_price = gp.Sum(i, investment_share[i] * consumer_price[i]) / gp.Sum(
        i, investment_share[i] * old_consumer_price[i]
    )
    income_growth = gp.Sum(i, price["value_added", i] * amount["value_added", i]) / (
        gp.Sum(i, old_value_added_price[i] * old_value_added[i])
    )
    earned_abroad = gp.Sum(
        i.where[old_exports[i] > 0],
        price["supply", i] * (1 + export_margin[i]) * exports[i],
    )
    paid_abroad = (
        gp.Sum(i.where[~capital_goods[i]], old_imports[i])
        + gp.Sum(capital_goods[i], capital_imports[i])
        + gp.Sum([i, j], imported_inputs[j, i] * imported_use[i])
    )
    foreign_balance = gp.Equation(
        m, "foreign_balance", description="imports are paid by exports and transfers"
    )
    foreign_balance[...] = paid_abroad == (
        earned_abroad
        + data.foreign_saving * investment_price
        + data.foreign_transfers * income_growth
    )

    # Goods
    final_use = (
        gp.Sum(r, consumption[i, r])
        + investment_share[i] * investment
        + public_consumption[i]
    )
    trade = gp.Equation(m, "trade", description="services that the margins pay for")
    trade[...] = gp.Sum(services[i], price["supply", i]) * trade_services == (
        gp.Sum(i, home_margin[i] * price["supply", i] * final_use)
        + gp.Sum(
            i.where[old_exports[i] > 0],
            export_margin[i] * price["supply", i] * exports[i],
        )
        + gp.Sum(i.where[~capital_goods[i]], import_margin[i] * old_imports[i])
        + gp.Sum(capital_goods[i], import_margin[i] * capital_imports[i])
        + gp.Sum([i, j], imported_inputs[j, i] * import_margin[j] * imported_use[i])
    )
    goods_market = gp.Equation(
        m, "goods_market", domain=i, description="all goods are used"
    )
    goods_market[i] = amount["supply", i] == (
        final_use
        + inventory_share[i] * investment
        + gp.Sum(j, home_inputs[i, j] * home_use[j])
        + exports[i].where[old_exports[i] > 0]
        + trade_services.where[services[i]]
        + gp.Sum(j, infrastructure_use[j]).where[infrastructure[i]]
    )

    return gp.Model(m, "india_equilibrium", equations=m.getEquations(), problem="CNS")


def welfare(model: gp.Model, data: Data) -> float:
    """Combine the consumption of all households and the investment in one number."""
    consumption = pd.Series(model.container["consumption"].toDict()).unstack()
    beyond_needs = consumption - data.basic_need * data.regions["people"]
    utility = (beyond_needs**data.spending_share).prod().sum()
    investment = model.container["investment"].toValue()
    return float(utility + data.investment_weight * investment)


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve()

    if model.solve_status != gp.SolveStatus.NormalCompletion or model.status not in (
        gp.ModelStatus.Solved,
        gp.ModelStatus.SolvedUnique,
    ):
        sys.exit(f"No equilibrium found: {model.status.name}")

    print(f"Welfare: {welfare(model, data):,.4f}")
    price = pd.Series(model.container["price"].toDict()).unstack(0)
    amount = pd.Series(model.container["amount"].toDict()).unstack(0)
    print(pd.DataFrame({"price": price["supply"], "supply": amount["supply"]}))


if __name__ == "__main__":
    main()
