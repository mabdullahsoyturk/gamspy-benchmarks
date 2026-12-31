"""Data of the lot sizing problem with product families.

The first lines of a file have the demand, with one line for each item and one number
for each period. After them come seven lines: setup times of the items, number of items
in each family, setup times of the families, holding costs, setup costs of the items,
setup costs of the families, and the capacity of each period.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    demand: pd.DataFrame  # one row for each item, and one column for each period
    items: pd.DataFrame  # columns family, setup_time, setup_cost, holding_cost
    families: pd.DataFrame  # columns setup_time, setup_cost
    capacity: pd.Series


def load(name: str = "40_24_10_7") -> Data:
    """Read an instance. Its name has the items, periods, families and a counter."""
    n_items, n_periods, n_families, _ = map(int, name.split("_"))
    text = locate(HERE, f"inst_{name}_CP_75").read_text()
    lines = [[float(value) for value in line.split()] for line in text.splitlines()]
    lines = [line for line in lines if line]
    demand, tables = lines[:n_items], lines[n_items:]
    item_time, sizes, family_time, holding, item_cost, family_cost, capacity = tables

    families = [f"family-{number}" for number in range(1, n_families + 1)]
    items = [f"item-{number}" for number in range(1, n_items + 1)]
    periods = range(1, n_periods + 1)
    return Data(
        demand=pd.DataFrame(demand, index=items, columns=periods),
        items=pd.DataFrame(
            {
                "family": [
                    family
                    for family, size in zip(families, sizes, strict=True)
                    for _ in range(int(size))
                ],
                "setup_time": item_time,
                "setup_cost": item_cost,
                "holding_cost": holding,
            },
            index=items,
        ),
        families=pd.DataFrame(
            {"setup_time": family_time, "setup_cost": family_cost}, index=families
        ),
        capacity=pd.Series(capacity, index=periods),
    )
