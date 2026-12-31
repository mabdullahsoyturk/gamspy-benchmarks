"""Data of the general equilibrium model of Cameroon in 1979/80.

The numbers are from the model `camcns` in the GAMS Model Library. There is only one
instance. Amounts are in billions of CFA francs at the prices of 1979/80, workers in
thousands and wages in millions of francs for a worker.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    sectors: pd.DataFrame  # one row for each sector, with its values in the base year
    inputs: pd.DataFrame  # goods (rows) for one unit of output of a sector (columns)
    capital_goods: pd.DataFrame  # goods (rows) in one unit of capital of a sector
    employment: pd.DataFrame  # one row for each sector and kind of labor in it
    wages: pd.Series  # average wage of each kind of labor in the base year
    public_consumption: float  # services that the government provides
    saving_rate: float  # of the households
    foreign_saving: float  # money that flows in from abroad


def load() -> Data:
    """Load the only instance."""
    exchange_rate = 0.21  # thousands of francs for a dollar
    return Data(
        sectors=pd.read_csv(DATA / "sectors.csv", index_col="sector"),
        inputs=pd.read_csv(DATA / "inputs.csv", index_col="good"),
        capital_goods=pd.read_csv(DATA / "capital_goods.csv", index_col="good"),
        employment=pd.read_csv(DATA / "employment.csv", index_col=["sector", "labor"]),
        wages=pd.Series(
            {
                "rural-workers": 0.11,
                "unskilled-workers": 0.15678,
                "skilled-workers": 1.8657,
            }
        ),
        public_consumption=135.03,
        saving_rate=0.09305,
        foreign_saving=36.841 * exchange_rate,  # from millions of dollars
    )


def calibrate(data: Data) -> tuple[pd.DataFrame, pd.Series]:
    """Compute the parameters with which the model reproduces the base year.

    All prices are 1 in the base year. Returns the parameters of the sectors and the
    part of the value added that goes to each kind of labor.
    """
    base = data.sectors
    home_sales = base["output"] - base["exports"]
    supply = home_sales + base["imports"]
    traded = base["imports"] > 0

    # Labor and capital share the value added.
    value_added = base["output"] * (1 - base["indirect_tax"] - data.inputs.sum())
    wages = data.employment["relative_wage"].mul(data.wages, level="labor")
    workers = data.employment["workers"]
    labor_share = (wages * workers).div(value_added, level="sector")
    capital_share = 1 - labor_share.groupby(level="sector").sum()
    labor_input = (workers**labor_share).groupby(level="sector").prod()

    # The imports and exports of the base year are the best choice at equal prices.
    import_power = 1 - 1 / base["import_elasticity"]
    ratio = (base["imports"] / home_sales) ** (1 - import_power)
    import_weight = ratio / (1 + ratio)
    import_mix = (
        import_weight * base["imports"].where(traded) ** import_power
        + (1 - import_weight) * home_sales**import_power
    ) ** (1 / import_power)
    export_power = 1 + 1 / base["export_elasticity"]
    ratio = (base["exports"] / home_sales) ** (1 - export_power)
    export_weight = (ratio / (1 + ratio)).where(traded)
    export_mix = (
        export_weight * base["exports"] ** export_power
        + (1 - export_weight) * home_sales**export_power
    ) ** (1 / export_power)

    parameters = pd.DataFrame(
        {
            "productivity": base["output"]
            / (labor_input * base["capital"] ** capital_share),
            "import_weight": import_weight,
            "import_scale": supply / import_mix,
            "export_weight": export_weight,
            "export_scale": base["output"] / export_mix,
        }
    )
    return parameters.where(traded, 0).assign(
        productivity=parameters["productivity"]
    ), labor_share
