"""Data of the general equilibrium model of Korea in 1963.

The numbers are from the model `korcns` in the GAMS Model Library. There is only one
instance. Amounts are in billions of won at the prices of 1968, workers in thousands and
wages in millions of won for a worker.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    sectors: pd.DataFrame  # one row for each sector
    inputs: pd.DataFrame  # goods (rows) for one unit of output of a sector (columns)
    capital_goods: pd.DataFrame  # goods (rows) in one unit of capital of a sector
    labor_share: pd.DataFrame  # part of the value added that goes to each kind of labor
    relative_wage: pd.DataFrame  # wage in a sector compared with the average
    workers: pd.Series  # of each kind of labor
    consumption_share: pd.Series  # part of the spending of the households
    saving_rate: float  # of the households
    income_tax: float
    government_consumption: float
    foreign_saving: float  # money that flows in from abroad and is saved
    foreign_loans: float  # money that flows in from abroad to the owners of capital
    base_year: pd.DataFrame  # observed values of each sector


SECTORS = ["agriculture", "industry", "services"]
LABOR = ["farm-labor", "factory-labor", "service-labor"]


def load() -> Data:
    """Load the only instance."""
    sectors = pd.DataFrame(
        {
            "indirect_tax": [0.01, 0.0392, 0.05],
            "government_share": [0.02, 0.07, 0.91],
            "investment_share": [0.13, 0.29, 0.58],
            "tariff": [0.1, 0.22751, 0.08084],
            "index_weight": [0.33263, 0.43486, 0.23251],
            "world_import_price": [0.90909, 0.81466, 0.92521],
            "world_export_price": [1.0, 1.0, 1.0],
            "capital": [657.5754, 338.7076, 1548.5192],
            "productivity": [0.61447, 1.60111, 0.52019],
            # Imports and home goods replace each other with this elasticity.
            "import_elasticity": [2.0, 0.66, 0.4],
            "import_weight": [0.2482, 0.05111, 0.00001],
            "import_scale": [1.59539, 1.34652, 1.01839],
            # Producers switch between exports and home sales with this elasticity.
            "export_elasticity": [2.0, 2.0, 2.0],
            "export_weight": [0.86628, 0.84602, 0.82436],
            "export_scale": [3.85424, 3.51886, 3.23592],
        },
        index=SECTORS,
    )
    base_year = pd.DataFrame(
        {
            "supply": [711.6443, 930.3509, 497.4428],
            "output": [657.3677, 840.05, 515.4296],
            "home_sales": [641.7037, 812.2222, 492.0307],
            "exports": [15.6639, 27.8278, 23.3988],
            "imports": [69.9406, 118.1287, 5.412],
            "consumption": [452.1765, 307.8561, 202.0416],
        },
        index=SECTORS,
    )
    return Data(
        sectors=sectors,
        inputs=pd.DataFrame(
            [
                [0.12591, 0.19834, 0.01407],
                [0.10353, 0.35524, 0.18954],
                [0.02358, 0.11608, 0.0839],
            ],
            index=SECTORS,
            columns=SECTORS,
        ),
        capital_goods=pd.DataFrame(
            [[0, 0, 0], [0.93076, 0.93774, 0.9308], [0.06924, 0.06226, 0.0692]],
            index=SECTORS,
            columns=SECTORS,
        ),
        labor_share=pd.DataFrame(
            [[0.38258, 0.0674, 0], [0, 0.53476, 0], [0, 0.16234, 0.42326]],
            index=SECTORS,
            columns=LABOR,
        ),
        relative_wage=pd.DataFrame(
            [[1, 0.5278, 0], [0, 1.21879, 0], [0, 1.11541, 1]],
            index=SECTORS,
            columns=LABOR,
        ),
        workers=pd.Series([2515.9, 1565.987, 948.1], index=LABOR),
        consumption_share=pd.Series([0.47, 0.31999, 0.21001], index=SECTORS),
        saving_rate=0.06,
        income_tax=0.0891,
        government_consumption=141.1519,
        foreign_saving=39.1744,
        foreign_loans=58.759,
        base_year=base_year,
    )
