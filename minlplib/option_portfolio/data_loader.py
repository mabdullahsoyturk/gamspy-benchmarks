"""Data of a portfolio with futures and options.

The numbers are from the model `worst` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    dates: pd.DataFrame  # one row for each date on which contracts end
    contracts: pd.DataFrame  # one row for each contract


def load() -> Data:
    """Load the only instance."""
    dates = pd.DataFrame(
        [
            ["june", 0.09167, 0.05245, 0.0857, 0.0388, 0.0788, 95.54],
            ["october", 0.33889, 0.06175, 0.095, 0.0368, 0.0768, 93.27],
            ["january", 0.58889, 0.0619, 0.0939, 0.0368, 0.0768, 91.03],
        ],
        columns=[
            "date",
            "years",  # until the date
            "lowest_rate",
            "highest_rate",
            "lowest_volatility",
            "highest_volatility",
            "spot_price",  # of what the contracts are about, the same for both issues
        ],
    ).set_index("date")
    contracts = pd.DataFrame(
        [
            ["june-1", "june", "future", 0, -35000, 96.6],
            ["october-1", "october", "future", 0, 15000, 96.6],
            ["june-2", "june", "future", 0, 74000, 96.15],
            ["october-2", "october", "future", 0, 20000, 95.8],
            ["october-3", "october", "call", 95, -30000, 3],
            ["october-4", "october", "call", 97, -30000, 1.5],
            ["october-5", "october", "put", 95, 5000, 0.25],
            ["october-6", "october", "put", 97, 15000, 1.2],
            ["january-1", "january", "future", 0, -290000, 95.8],
            ["january-2", "january", "call", 95, 25000, 0.9],
            ["january-3", "january", "call", 97, -50000, 0.9],
            ["january-4", "january", "call", 99, 25000, 0.9],
            ["january-5", "january", "put", 99, 50000, 0.9],
        ],
        columns=["contract", "date", "type", "strike", "units", "price"],
    ).set_index("contract")
    return Data(dates, contracts)
