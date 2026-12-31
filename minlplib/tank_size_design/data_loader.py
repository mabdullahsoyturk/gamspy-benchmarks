"""Data of the tank size design problem.

The numbers are from the model `tanksize` in the GAMS Model Library. There is only one
instance. Times are in days. The source uses tons and cubic meters as the same unit.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    products: pd.DataFrame  # one row for each product
    campaigns: int  # campaigns in a cycle
    tank_cost: float  # cost per day of a tank, for the square root of its size


def load() -> Data:
    """Load the only instance."""
    products = pd.DataFrame(
        [
            ("P1", 15, 50, 643, 4018.36, 1, 40, 4190, 0.4, 18.8304, 10),
            ("P2", 15, 50, 536, 3348.63, 1, 40, 3492, 0.2, 19.2934, 20),
            ("P3", 7, 50, 214, 1339.45, 1, 40, 1397, 0.1, 19.7563, 30),
        ],
        columns=[
            "product",
            "min_rate",  # least amount made in a day
            "max_rate",  # most amount made in a day
            "min_stock",
            "max_stock",
            "min_run",  # shortest production in a campaign
            "max_run",  # longest production in a campaign
            "demand",  # per year
            "setup_time",
            "storage_cost",  # per ton and year
            "setup_cost",
        ],
    ).set_index("product")
    products[["demand", "storage_cost"]] /= 365
    return Data(products=products, campaigns=3, tank_cost=0.3271)
