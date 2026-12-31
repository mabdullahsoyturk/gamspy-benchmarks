"""Data of the general equilibrium model of India in 1973/74.

The numbers are from the model `gancns` in the GAMS Model Library. There is only one
instance. Amounts are in units of 100 million rupees and people in millions.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
SECTORS = [
    "agriculture",
    "consumer-goods",
    "capital-goods",
    "intermediate-goods",
    "infrastructure",
    "services",
]


@dataclass(frozen=True)
class Data:
    base_year: pd.DataFrame  # observed values of each sector
    sectors: pd.DataFrame  # taxes, margins and elasticities of each sector
    home_inputs: pd.DataFrame  # goods (rows) in one unit of home inputs of a sector
    imported_inputs: pd.DataFrame  # the same for imported inputs
    regions: pd.DataFrame  # one row for each region
    spending_share: pd.DataFrame  # part of the remaining money for a good in a region
    basic_need: pd.DataFrame  # amount of a good for a person before all other goods
    income_share: pd.DataFrame  # part of a sector's income that goes to a region
    income_tax: pd.Series  # on wages and self-employment in each sector
    profit_tax: pd.Series  # on the income from capital in each sector
    supply_elasticity: float  # between home and imported capital goods
    government_transfers: float  # money from the government to the households
    foreign_transfers: float  # money from abroad to the households, can be negative
    foreign_saving: float  # money that flows in from abroad and is invested
    investment_weight: float  # weight of the investment in the welfare


def load() -> Data:
    """Load the only instance."""
    base_year = pd.read_csv(DATA / "base_year.csv", index_col="sector")
    people = ["wage_workers", "self_employed"]
    money = base_year.columns.difference(people)
    base_year[money] = base_year[money].astype(float) / 100  # from millions of rupees

    sectors = pd.read_csv(DATA / "sectors.csv", index_col="sector")
    elasticities = sectors.columns[sectors.columns.str.endswith("elasticity")]
    sectors[elasticities] *= 1.2  # as in the source

    rural_share = pd.Series([1, 0.4635, 0, 0, 0, 0.4635], index=SECTORS)
    outside_agriculture = pd.Series([0, 1, 1, 1, 1, 1], index=SECTORS)
    return Data(
        base_year=base_year,
        sectors=sectors,
        home_inputs=pd.read_csv(DATA / "home_inputs.csv", index_col="good"),
        imported_inputs=pd.read_csv(DATA / "imported_inputs.csv", index_col="good"),
        regions=pd.DataFrame(
            {
                "people": [122, 458],
                "wage": [74, 11.163208],
                "self_employed_wage": [13.928, 11.182506],
                "old_self_employed_wage": [13.7343, 11.2507],
                # Spending for a person is exp(level) * income ** exponent.
                "spending_level": [0.376842, 0.309118],
                "spending_exponent": [0.76777, 0.77814],
                "transfer_share": [0.2, 0.8],
            },
            index=["urban", "rural"],
        ),
        spending_share=pd.DataFrame(
            {
                "urban": [0.32629, 0.257648, 0.028424, 0.039263, 0.011206, 0.337169],
                "rural": [0.482105, 0.26756, 0.02644, 0.015185, 0.00897, 0.19974],
            },
            index=SECTORS,
        ),
        basic_need=pd.DataFrame(
            {
                "urban": [2.228551, 0.300443, -0.02261, 0.096637, 0.07928, -0.59266],
                "rural": [2.037878, 0.332562, 0.002407, 0.128932, 0.092737, 0.064369],
            },
            index=SECTORS,
        ),
        income_share=pd.DataFrame({"urban": 1 - rural_share, "rural": rural_share}),
        income_tax=0.045 * outside_agriculture,
        profit_tax=0.11 * outside_agriculture,
        supply_elasticity=0.9,
        government_transfers=46.7 + 90.9,
        foreign_transfers=19.2 - 32.5,
        foreign_saving=47.9,
        investment_weight=7,
    )


def fit_stage(
    total: pd.Series,
    first: pd.Series,
    first_price: pd.Series,
    second: pd.Series,
    second_price: pd.Series,
    elasticity: pd.Series,
) -> pd.DataFrame:
    """Fit a production function with two inputs to the amounts of the base year.

    The amounts are then the cheapest ones at the given prices.
    """
    ratio = (first / second) ** (1 / elasticity) * first_price / second_price
    weight = ratio / (1 + ratio)
    power = 1 - 1 / elasticity
    mix = (weight * first**power + (1 - weight) * second**power) ** (1 / power)
    return pd.DataFrame(
        {
            "weight": weight,
            "scale": total / mix,
            "elasticity": elasticity,
            "old_amount": total,
        }
    )


def calibrate(data: Data) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute the parameters with which the model comes close to the base year.

    Returns the parameters of each production stage and sector, and the amounts of each
    sector that the model needs. The price of each stage is 1 in the base year.
    """
    base = data.base_year
    sectors = data.sectors
    region = pd.Series("urban", index=SECTORS)
    region["agriculture"] = "rural"
    one = pd.Series(1.0, index=SECTORS)

    # Sectors without self-employed people only have capital in the first stage.
    ownership = base["capital_income"] + base["self_employed_income"]
    owned = base["self_employed"].where(base["self_employed"] > 0)
    ownership_fit = fit_stage(
        ownership,
        base["capital"],
        base["capital_income"] / base["capital"],
        owned,
        region.map(data.regions["self_employed_wage"]),
        sectors["ownership_elasticity"],
    )
    ownership_fit["weight"] = ownership_fit["weight"].fillna(1)
    ownership_fit["scale"] = ownership_fit["scale"].fillna(ownership / base["capital"])

    value_added = ownership + base["wage_income"]
    value_added_fit = fit_stage(
        value_added,
        ownership,
        one,
        base["wage_workers"],
        region.map(data.regions["wage"]),
        sectors["value_added_elasticity"],
    )

    home_price = (1 + sectors["home_input_tax"]).reindex(data.home_inputs.index)
    home_price = home_price @ data.home_inputs
    import_price = 1 + sectors["import_margin"] + sectors["imported_input_tax"]
    import_price = (
        import_price.reindex(data.imported_inputs.index) @ data.imported_inputs
    )
    home_cost = base["home_inputs"] + base["home_input_tax"]
    import_cost = (
        base["imported_inputs"] * (1 + sectors["import_margin"])
        + base["imported_input_tax"]
    )
    inputs = home_cost + import_cost
    inputs_fit = fit_stage(
        inputs,
        home_cost / home_price,
        home_price,
        import_cost / import_price,
        import_price,
        sectors["inputs_elasticity"],
    )

    product = value_added + inputs
    product_fit = fit_stage(
        product, value_added, one, inputs, one, sectors["product_elasticity"]
    )
    output = product + base["infrastructure"]
    output_fit = fit_stage(
        output, product, one, base["infrastructure"], one, sectors["output_elasticity"]
    )

    # Only capital goods from abroad differ from those made at home.
    capital_goods = pd.Series(SECTORS, index=SECTORS) == "capital-goods"
    import_cost = 1 + sectors["import_margin"] + sectors["import_tax"]
    supply = output + import_cost * base["imports"]
    supply_fit = fit_stage(
        supply,
        output,
        one,
        base["imports"].where(capital_goods),
        import_cost,
        one * data.supply_elasticity,
    )[capital_goods]

    stages = pd.concat(
        {
            "ownership": ownership_fit,
            "value_added": value_added_fit,
            "inputs": inputs_fit,
            "product": product_fit,
            "output": output_fit,
            "supply": supply_fit,
        }
    )

    # The source leaves out the investment in services.
    investment = base["investment"].where(base.index != "services", 0)
    total_investment = investment.sum() + base["inventory"].sum()
    amounts = pd.DataFrame(
        {
            "investment_share": investment / total_investment,
            "inventory_share": base["inventory"] / total_investment,
            "public_consumption": base["public_consumption"]
            / (1 + sectors["consumption_tax"] + sectors["home_margin"]),
        }
    )
    return stages, amounts
