"""Data of the batch plant design problem with storage tanks.

`products.csv` has the demand, and `stages.csv` has the numbers for each product and
stage. They are from the example `batchProcessing` of Pyomo, and the limits are in its
code.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    demand: pd.Series  # amount of each product
    size_factor: pd.DataFrame  # volume for a unit of product, one column for each stage
    time: pd.DataFrame  # hours for a batch, one column for each stage
    horizon: float  # hours in which everything is made
    most_units: int  # in each stage, for units that work together or in turns
    volume: tuple[float, float]  # least and largest volume of a unit
    tank: tuple[float, float]  # least and largest volume of a tank
    no_tank: float  # tiny volume instead of 0 if there is no tank
    tank_factor: float  # volume of a tank for a unit of product in a batch
    most_change: float  # how much larger a batch can be on one side of a tank
    unit_cost: tuple[float, float]  # factor and exponent of the volume
    tank_cost: tuple[float, float]


def load() -> Data:
    """Load the instance `batchs101006m`."""
    stages = pd.read_csv(DATA / "stages.csv")
    stages["stage"] = [f"stage-{number}" for number in stages["stage"]]
    tables = stages.pivot(index="product", columns="stage")
    order = stages["stage"].unique()
    return Data(
        demand=pd.read_csv(DATA / "products.csv", index_col="product")["demand"],
        size_factor=tables["size_factor"][order],
        time=tables["time"][order],
        horizon=6000,
        most_units=6,
        volume=(300, 3500),
        tank=(100, 15000),
        no_tank=1e-4,
        tank_factor=10,
        most_change=3,
        unit_cost=(250, 0.6),
        tank_cost=(150, 0.5),
    )
