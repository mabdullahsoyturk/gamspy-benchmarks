"""Data of the chance-constrained feed mix problem.

The numbers are from the model `chance` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    price: pd.Series  # price of a ton of each feed
    requirement: pd.Series  # least content of each nutrient in the mix, in percent
    mean: pd.DataFrame  # average percentage of each nutrient (row) in each feed
    variance: pd.DataFrame  # variance of that content
    z: float  # quantile of the normal distribution for the required probability


def load() -> Data:
    """Load the only instance."""
    feeds = ["barley", "oats", "sesame", "groundnut meal"]
    nutrients = ["protein", "fats"]
    return Data(
        price=pd.Series([24.55, 26.75, 39.00, 40.50], index=feeds),
        requirement=pd.Series([21, 5], index=nutrients),
        mean=pd.DataFrame(
            [[12.0, 11.9, 41.8, 52.1], [2.3, 5.6, 11.1, 1.3]],
            index=nutrients,
            columns=feeds,
        ),
        variance=pd.DataFrame(
            [[0.28, 0.19, 20.5, 0.62], [0, 0, 0, 0]], index=nutrients, columns=feeds
        ),
        z=1.645,  # for a probability of 95%
    )
