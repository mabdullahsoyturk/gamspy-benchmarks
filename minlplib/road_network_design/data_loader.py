"""Data of the road network design problem.

The numbers are from the problem `STEENBRF` in the CUTEst collection. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    roads: pd.DataFrame  # one row for each road, which has two directions
    trips: pd.DataFrame  # one row for each trip, with the amount of traffic
    investment: float  # cost of a road with length and capacity 1
    travel: float  # cost of traffic on an empty road with length 1
    congestion: float  # extra cost if the traffic is as large as the capacity
    least_capacity: float


def load() -> Data:
    """Load the only instance."""
    roads = pd.DataFrame(
        [
            (1, 2, 35),
            (1, 3, 40),
            (1, 7, 30),
            (2, 4, 100),
            (2, 7, 15),
            (2, 8, 55),
            (3, 5, 100),
            (3, 7, 25),
            (3, 8, 60),
            (4, 6, 35),
            (4, 8, 55),
            (4, 9, 15),
            (5, 6, 40),
            (5, 8, 60),
            (5, 9, 25),
            (6, 9, 30),
            (7, 8, 50),
            (8, 9, 50),
        ],
        columns=["from", "to", "length"],
    ).astype({"from": str, "to": str})
    roads["investment_share"] = 1.0
    roads.loc[3, "investment_share"] = 0.5  # the source halves the cost of this road
    trips = pd.DataFrame(
        [
            (2, 3, 2000),
            (2, 4, 2000),
            (2, 5, 1000),
            (3, 4, 1000),
            (3, 5, 2000),
            (4, 5, 1000),
            (3, 2, 200),
            (4, 2, 200),
            (5, 2, 100),
            (4, 3, 100),
            (5, 3, 200),
            (5, 4, 100),
        ],
        columns=["from", "to", "traffic"],
        index=[f"trip-{number}" for number in range(1, 13)],
    ).astype({"from": str, "to": str})
    return Data(
        roads=roads,
        trips=trips,
        investment=0.01,
        travel=0.01,
        congestion=0.01,
        least_capacity=0.01,
    )
