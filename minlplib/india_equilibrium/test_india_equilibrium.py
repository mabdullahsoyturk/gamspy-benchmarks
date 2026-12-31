import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from minlplib.india_equilibrium.data_loader import calibrate, load
from minlplib.india_equilibrium.gamspy_model import build_model, welfare

REFERENCE = Published(6395.5444, "MINLPLib, solution point 1 of gancns")


def test_india_equilibrium():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.solve_status == gp.SolveStatus.NormalCompletion
    assert model.status in (gp.ModelStatus.Solved, gp.ModelStatus.SolvedUnique)
    assert REFERENCE.matches(welfare(model, data))


def test_government_budget():
    # The government spends and saves what it gets from taxes. The model has no equation
    # for this, but it follows from the others. One amount is missing, as in the source:
    # nobody pays the trade margin on what the government uses.
    data = load()
    model = build_model(data)
    model.solve()

    def values(name: str) -> pd.Series:
        return pd.Series(model.container[name].toDict())

    base, sectors, regions = data.base_year, data.sectors, data.regions
    amounts = calibrate(data)[1]
    price = values("price")["supply"]
    consumer_price = values("consumer_price")
    consumption = values("consumption").unstack()
    investment = model.container["investment"].toValue()
    region = pd.Series("urban", index=price.index)
    region["agriculture"] = "rural"

    # Income of the households at the new prices
    wages = region.map(regions["wage"]) * values("wage_workers")
    self_employed = values("self_employed").drop("infrastructure")
    owners = region.map(values("owner_wage")) * self_employed
    earned = wages.add(owners, fill_value=0)
    capital_income = values("capital_return") * base["capital"]
    private_income = capital_income.drop("infrastructure")
    rent = values("rent") * base["infrastructure"]
    value_added = values("price")["value_added"] * values("amount")["value_added"]
    old_value_added = sectors["old_value_added_price"] * sectors["old_value_added"]
    growth = value_added.sum() / old_value_added.sum()
    income = (
        ((1 - data.income_tax) * earned).sum()
        + ((1 - data.profit_tax) * private_income).sum()
        + rent.sum()
    ) + growth * (data.government_transfers + data.foreign_transfers)
    household_saving = income - consumption.mul(consumer_price, axis=0).sum().sum()

    # The savings of the government are what is missing for the investment.
    new_capital = amounts["investment_share"] * investment
    old_investment = amounts["investment_share"].dot(sectors["old_consumer_price"])
    foreign_saving = (
        data.foreign_saving
        * amounts["investment_share"].dot(consumer_price)
        / old_investment
    )
    government_saving = (
        new_capital.dot(consumer_price)
        + (amounts["inventory_share"] * investment).dot(price)
        + price["infrastructure"] * base["infrastructure"].sum()
        - household_saving
        - foreign_saving
        - capital_income["infrastructure"]
    )

    # Taxes. The government also gets the difference between the price of imports at
    # home and what they cost with the margin.
    home_goods = data.home_inputs @ values("home_use")
    imported_goods = data.imported_inputs @ values("imported_use")
    imports = base["imports"].copy()
    imports["capital-goods"] = values("capital_imports")["capital-goods"]
    import_gain = price - 1 - sectors["import_margin"]
    import_gain["capital-goods"] = sectors.loc["capital-goods", "import_tax"]
    taxes = (
        (sectors["home_input_tax"] * price * home_goods).sum()
        + (sectors["imported_input_tax"] * imported_goods).sum()
        + import_gain.dot(imports)
        + data.income_tax.dot(earned)
        + (data.profit_tax * private_income).sum()
        + (sectors["consumption_tax"] * price).dot(
            consumption.sum(axis=1) + new_capital
        )
    )
    used = price * amounts["public_consumption"]
    spent = used.sum() + data.government_transfers * growth
    unpaid_margin = sectors["home_margin"].dot(used)
    assert spent + unpaid_margin + government_saving == pytest.approx(taxes)
    assert unpaid_margin == pytest.approx(2.052, abs=1e-3)
