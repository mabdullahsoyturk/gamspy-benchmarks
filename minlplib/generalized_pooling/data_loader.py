"""Data of the generalized pooling problem.

The numbers are from the files `generalizedpooling_*.gms` of R. Misener and C. A.
Floudas on minlp.org.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
NAMES = ("lee1", "lee2", "meyer4")
MEYER_LIMITS = [5, 5, 10]  # largest quality values of the product
UNIT_COST = 3603.4 / 3600  # of a pipe, for each unit of flow and of distance
PIPE_COST = 124.6  # of building a pipe, for each unit of distance


@dataclass(frozen=True)
class Data:
    """The numbers of one instance. Qualities are the columns of three tables."""

    feeds: pd.DataFrame  # most that can be used, and cost of using the feed
    pools: pd.DataFrame  # largest flow, cost for each unit, and cost of building it
    products: pd.DataFrame  # price and amount
    links: pd.DataFrame  # start, end, cost for each unit, cost of building, least flow
    feed_quality: pd.DataFrame  # value of each quality (column) for each feed (row)
    removal: pd.DataFrame  # share of each quality that a pool (row) removes
    lowest: pd.DataFrame  # value of each quality for each product (row)
    highest: pd.DataFrame
    growth: int = 1  # of the intervals in the relaxation: 1 means equal intervals


def load(name: str = "lee1") -> Data:
    if name not in NAMES:
        raise ValueError(f"Unknown instance: {name}")
    feeds, pools, links = (
        pd.read_csv(DATA / name / f"{table}.csv")
        for table in ("feeds", "pools", "links")
    )
    feeds, pools = feeds.set_index("feed"), pools.set_index("pool")
    quality = feeds.filter(like="quality")

    if name == "meyer4":
        amount = feeds["amount"].sum()  # all feeds must be treated
        products = pd.DataFrame({"price": 0, "amount": amount}, ["S1"])
        highest = pd.DataFrame([MEYER_LIMITS], ["S1"], quality.columns)
        removal = pools.filter(like="removal").set_axis(quality.columns, axis=1)
        links["cost"] = links["distance"] * UNIT_COST
        links["fixed_cost"] = links["distance"] * PIPE_COST
        return Data(
            feeds=pd.DataFrame({"most": feeds["amount"], "fixed_cost": 0}),
            pools=pools[["cost", "fixed_cost"]].assign(most=amount),
            products=products,
            links=links.drop(columns="distance").assign(least=0.2),
            feed_quality=quality,
            removal=removal,
            lowest=highest * 0,
            highest=highest,
            growth=2,
        )

    products = pd.read_csv(DATA / name / "products.csv").set_index("product")
    amount = products["amount"].sum()
    deliveries = pd.MultiIndex.from_product(
        [pools.index, products.index], names=["start", "end"]
    )
    links = pd.concat([links, deliveries.to_frame(index=False).assign(cost=0)])
    exact = products.filter(like="quality")
    return Data(
        feeds=feeds[["fixed_cost"]].assign(most=amount),
        pools=pools.assign(cost=0, most=amount),
        products=products[["price", "amount"]],
        links=links.assign(fixed_cost=0, least=0),
        feed_quality=quality,
        removal=pd.DataFrame(0, pools.index, quality.columns),
        lowest=exact,
        highest=exact,
    )
