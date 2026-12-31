"""Data of the structural change problem.

The numbers are from the model `chenery` in the GAMS Model Library, which has several
sets of elasticities. This is the set called "medium.a", which its instance uses.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    inputs: pd.DataFrame  # units of each good (row) used to make a unit of another one
    sectors: pd.DataFrame  # demand and production of each sector (row)
    trade: pd.DataFrame  # import costs and export revenues of each traded good (row)
    labor: float  # labor in the economy
    capital: float  # capital in the economy
    trade_deficit: float  # most foreign money that imports can cost more than exports
    capital_price_limit: float  # highest price of capital, for a labor price of 1


def load() -> Data:
    """Load the only instance."""
    sectors = ["light industry", "food", "heavy industry", "services"]
    return Data(
        inputs=pd.DataFrame(
            [[0.1, 0, 0, 0], [0.2, 0.1, 0, 0], [0.2, 0.3, 0.1, 0]],
            index=["food", "heavy industry", "services"],
            columns=sectors,
        ),
        sectors=pd.DataFrame(
            {
                "base demand": [100, 230, 220, 450],
                "price elasticity": [-0.674, -0.246, -0.587, -0.352],
                "substitution": [0.11, 0.29, 0.2, 0.05],
                "capital weight": [0.326, 0.443, 0.991, 0.00798],
                "efficiency": [3.97, 3.33, 1.67, 1.84],
            },
            index=sectors,
        ),
        trade=pd.DataFrame(
            {
                "import cost": [1.0, 1.0, 1.0],
                "import cost increase": [0.005, 0.0157, 0.00178],
                "export revenue": [1.0, 1.1, 1.0],
                "export revenue decrease": [0.005, 0.001, 0.01],
            },
            index=sectors[:3],
        ),
        labor=750,
        capital=500,
        trade_deficit=0,
        capital_price_limit=4,
    )
