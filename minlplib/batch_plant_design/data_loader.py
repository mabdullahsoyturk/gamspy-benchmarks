"""Data of a batch plant.

The numbers are from the model `batchdes` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    demand: pd.Series  # kg of each product
    stages: pd.DataFrame  # one row for each stage
    size_factor: pd.DataFrame  # liters for a kg, one row for each product
    hours: pd.DataFrame  # of a batch, one row for each product
    horizon: float  # hours for the whole production
    smallest_unit: float  # liters
    largest_unit: float  # liters
    most_units: int  # in parallel at a stage


def load() -> Data:
    """Load the only instance."""
    stages = ["mixer", "reactor", "centrifuge"]
    return Data(
        demand=pd.Series({"A": 200000, "B": 150000}),
        stages=pd.DataFrame(
            {"cost": [250, 500, 340], "cost_exponent": [0.6, 0.6, 0.6]}, index=stages
        ),
        size_factor=pd.DataFrame([[2, 3, 4], [4, 6, 3]], ["A", "B"], stages),
        hours=pd.DataFrame([[8, 20, 4], [10, 12, 3]], ["A", "B"], stages),
        horizon=6000,
        smallest_unit=250,
        largest_unit=2500,
        most_units=3,
    )
