"""Data of the pooling problem with limits on the emissions.

The numbers are from the files `EPA_pooling.gms` and `EPA_pooling_TC1.inc` or
`EPA_pooling_TC3.inc` of R. Misener, C. E. Gounaris and C. A. Floudas on minlp.org.
One term for benzene is corrected, see the README.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"

# Most emissions for each instance: voc and nox in mg/mile, and toxic
MOST_EMISSIONS = {
    "epa1": {"voc": 1200, "nox": 1300, "toxic": 90},
    "epa3": {"voc": 1600, "nox": 1300, "toxic": 95},
}


@dataclass(frozen=True)
class Data:
    feeds: pd.DataFrame  # cost, least and most amount
    feed_quality: pd.DataFrame  # feed, quality
    pools: pd.Series  # size
    products: pd.DataFrame  # price, least and most amount
    limits: pd.DataFrame  # least and most for each product and quality
    pipes: pd.DataFrame  # from a feed to a pool or a product
    most_emissions: dict[str, float]
    # Factor for each pollutant and quality, for normal and for higher emitters
    coefficients: pd.DataFrame
    # Emissions of the base fuel in mg/mile, and the shares of both types of cars
    base: pd.DataFrame


def load(name: str) -> Data:
    folder = DATA / name
    feeds = pd.read_csv(folder / "feeds.csv", index_col="feed")
    amounts = ["cost", "least", "most"]
    return Data(
        feeds=feeds[amounts],
        feed_quality=feeds.drop(columns=amounts),
        pools=pd.read_csv(folder / "pools.csv", index_col="pool")["size"],
        products=pd.read_csv(folder / "products.csv", index_col="product"),
        limits=pd.read_csv(folder / "limits.csv", index_col=["product", "quality"]),
        pipes=pd.read_csv(folder / "pipes.csv"),
        most_emissions=MOST_EMISSIONS[name],
        coefficients=pd.read_csv(
            DATA / "coefficients.csv", index_col=["pollutant", "factor"]
        ),
        base=pd.DataFrame(
            {
                "voc": [907, 0.444, 0.556],
                "nox": [1340, 0.738, 0.262],
                "benzene": [53.54, 0.444, 0.556],
                "formaldehyde": [9.7, 0.444, 0.556],
                "acetaldehyde": [4.44, 0.444, 0.556],
                "butadiene": [9.38, 0.444, 0.556],
            },
            index=["amount", "normal", "higher"],
        ).T,
    )
