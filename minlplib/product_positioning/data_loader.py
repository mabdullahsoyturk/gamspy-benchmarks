"""Data of the product positioning problem.

The numbers are from the model `optprloc` in the MacMINLP collection. The files have the
customers and the products that are already sold. The numbers of the new product are
below. There is only one instance.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    revenue: pd.Series  # from each customer that buys the new product
    ideal: pd.DataFrame  # what a customer wants, one row for each customer
    weight: pd.DataFrame  # how much a feature matters to a customer
    products: pd.DataFrame  # features of the products that are already sold
    features: pd.DataFrame  # limits and costs of each feature of the new product
    limits: pd.DataFrame  # one row for each limit on a sum of features


def load() -> Data:
    """Load the only instance."""
    names = [f"feature-{number}" for number in range(1, 6)]
    customers = pd.read_csv(DATA / "customers.csv", index_col="customer")
    products = pd.read_csv(DATA / "products.csv", index_col="product")
    return Data(
        revenue=customers["revenue"],
        ideal=customers.filter(like="ideal").set_axis(names, axis=1),
        weight=customers.filter(like="weight").set_axis(names, axis=1),
        products=products.set_axis(names, axis=1),
        features=pd.DataFrame(
            {
                "lower": [2, 0, 3, 0, 4],
                "upper": [4.5, 8, 9, 5, 10],
                "cost": [0, -0.9, -0.5, 0, 1],
                "square_cost": [0.6, 0, 0, 0.1, 0],
            },
            index=names,
        ),
        # Weights of the features, and the most that their sum can be
        limits=pd.DataFrame(
            [
                [1, -1, 1, 1, 1, 10],
                [0.6, -0.9, -0.5, 0.1, 1, -0.64],
                [-1, 1, -1, 1, -1, -0.69],
                [0.157, 0.05, 0, 0, 0, 1.5],
                [0, -0.25, 0, -1.05, 0.3, -4.5],
            ],
            columns=[*names, "most"],
            index=[f"limit-{number}" for number in range(1, 6)],
        ),
    )
