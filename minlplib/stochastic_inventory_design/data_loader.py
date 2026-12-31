"""Data of the supply chain design problem with stochastic inventory.

The numbers are from the file `Model_P2.gms` of F. You and I. E. Grossmann on minlp.org.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    centers: pd.DataFrame  # opening cost, cost of an order, and fixed and unit shipping
    retailers: pd.DataFrame  # mean and standard deviation of the demand on a day
    distance_cost: pd.DataFrame  # from each center (column) to each retailer
    transport_weight: float = 0.01
    inventory_weight: float = 0.01
    days: int = 250  # in a year
    lead_time: float = 7  # days between an order and its arrival
    holding_cost: float = 12  # for one unit in a year
    service: float = 1.96  # standard deviations in the safety stock


def load() -> Data:
    centers = ["1", "2", "3"]
    retailers = ["1", "2", "3", "4", "5", "6"]
    return Data(
        centers=pd.DataFrame(
            {
                "opening_cost": [100, 100, 100],
                "order_cost": [10, 10, 10],
                "fixed_shipping": [1.3, 1.0, 1.4],
                "unit_shipping": [0.24, 0.20, 0.28],
            },
            centers,
        ),
        retailers=pd.DataFrame(
            {
                "demand": [95, 157, 46, 234, 75, 192],
                "deviation": [30, 50, 25, 80, 25, 80],
            },
            retailers,
        ),
        distance_cost=pd.DataFrame(
            [
                [0.04, 2.00, 2.88],
                [0.08, 1.36, 1.32],
                [0.36, 0.08, 1.04],
                [0.88, 0.10, 0.52],
                [1.52, 1.80, 0.12],
                [3.36, 2.28, 0.08],
            ],
            retailers,
            centers,
        ),
    )
