"""Data of the water treatment network design problem.

The numbers are from the file `flowbased.gms` of J. Ruiz and I. E. Grossmann on
minlp.org.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    streams: pd.DataFrame  # flow of the water and of each contaminant
    removal: pd.DataFrame  # share of each contaminant that a unit (row) removes
    units: pd.DataFrame  # least flow and cost factors of each treatment unit
    limit: pd.Series  # largest flow of each contaminant that leaves the plant
    most_flow: float = 40  # through a unit
    exponent: float = 0.7  # of the flow in the investment cost


def load() -> Data:
    names = ["1", "2", "3", "4", "5"]
    contaminants = ["A", "B", "C", "D"]
    return Data(
        streams=pd.DataFrame(
            [
                [10, 1, 1, 1, 1],
                [15, 2, 0, 0, 1],
                [5, 1, 0, 1, 2],
                [20, 3, 1, 1, 0],
                [10, 2, 2, 0, 0],
            ],
            names,
            ["water", *contaminants],
        ),
        removal=pd.DataFrame(
            [
                [0.95, 0.95, 0.60, 0],
                [0.80, 0.80, 0.60, 0],
                [0, 0.60, 0.95, 0.95],
                [0, 0.60, 0.80, 0.85],
                [0, 0.60, 0.85, 0.80],
            ],
            names,
            contaminants,
        ),
        units=pd.DataFrame(
            {
                "least_flow": [5, 3, 4, 3, 1],
                "operating_cost": [8000] * 5,
                "investment_cost": [1500, 1000, 4000, 3000, 3000],
            },
            names,
        ),
        limit=pd.Series(3, contaminants),
    )
