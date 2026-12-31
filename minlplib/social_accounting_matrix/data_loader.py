"""Data of a social accounting matrix with errors.

The numbers are from the model `cesam2` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd

ACCOUNTS = [
    "activities",
    "goods",
    "factors",
    "companies",
    "households",
    "government",
    "public-investment",
    "capital",
    "abroad",
]


@dataclass(frozen=True)
class Data:
    matrix: pd.DataFrame  # what an account (row) gets from another one (column)
    trusted_shares: list[str]  # columns where the shares are known, not the amounts
    total_error: float  # relative standard error of the totals of the accounts
    product_error: float  # the same for the two values of the domestic product
    cell_error: float  # the same for the amounts and shares


def load() -> Data:
    """Load the only instance. The amounts are divided by 1,000."""
    rows = [
        [0, 14827.424, 0, 0, 2101.049, -0.327, 0, 0, 1488.157],
        [7917.504, 0, 0, 0, 6953.332, 1564.5, 2518.5, 2597.798, 0],
        [9805.414, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 3699.706, 0, 0, 33, 0, 0, 0],
        [0, 0, 6000, 3300, 0, 29.6, 0, 0, 200],
        [733.6, 357.4, 74.4, 165.2, 139.5, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 1712.3],
        [0, 0, 0, 150, 649.156, -356.673, -406.2, 0, 2163.857],
        [0, 5573.815, 0, 0, 0, 0, 0, 0, 0],
    ]
    return Data(
        matrix=pd.DataFrame(rows, index=ACCOUNTS, columns=ACCOUNTS) / 1000,
        trusted_shares=["activities", "factors", "companies", "households"],
        total_error=0.05,
        product_error=0.05,
        cell_error=0.25,
    )
