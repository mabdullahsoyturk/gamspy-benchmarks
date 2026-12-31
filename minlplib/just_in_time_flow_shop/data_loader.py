"""Data of the just-in-time flow shop problem.

The numbers are the first case of the model `jit` in the GAMS Model Library. The tables
have a row for each product and a column for each stage.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    demand: pd.Series  # of each product
    batch: pd.Series  # size of a batch of each product
    share: pd.DataFrame  # part of the machines that works on the product
    unit_time: pd.DataFrame  # time for one unit on one machine
    delay_cost: pd.DataFrame  # cost of the time that a batch spends at a stage
    imbalance_cost: pd.DataFrame  # cost of different rates at a stage and the next one
    machine_cost: pd.Series  # price of a machine at each stage
    machine_resource: pd.Series  # resource that a machine needs, such as space
    budget: float
    resource: float


STAGES = ["s1", "s2", "s3", "s4"]
PRODUCTS = ["p1", "p2", "p3"]


def load() -> Data:
    """Load the only instance."""
    machine_cost = pd.Series([5000, 5500, 4000, 6000], index=STAGES)
    # A more expensive machine is faster.
    speedup = _table([[0.2, 0.3, 0.4, 0.3], [0.1, 0.4, 0.3, 0.2], [0.2, 0.3, 0.2, 0.2]])
    return Data(
        demand=pd.Series([3000, 2000, 4000], index=PRODUCTS),
        batch=pd.Series([800, 700, 900], index=PRODUCTS),
        share=_table(
            [[0.2, 0.4, 0.5, 0.5], [0.6, 0.3, 0.3, 0.2], [0.2, 0.3, 0.2, 0.3]]
        ),
        unit_time=1 - speedup * machine_cost / 100_000,
        delay_cost=_table([[2, 1.5, 3, 2], [3, 2.5, 1, 2], [2, 2, 2, 1]]),
        imbalance_cost=100_000
        * _table([[60, 90, 60, 80], [90, 80, 80, 70], [80, 100, 80, 90]]),
        machine_cost=machine_cost,
        machine_resource=pd.Series([60, 50, 80, 40], index=STAGES),
        budget=6_000_000,
        resource=3000,
    )


def _table(rows: list[list[float]]) -> pd.DataFrame:
    return pd.DataFrame(rows, index=PRODUCTS, columns=STAGES)
