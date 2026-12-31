"""Read OR-Library warehouse location files.

Customers are supplied from warehouses, and using a warehouse has a fixed cost. The
capacitated and the uncapacitated problem use the same files.
"""

from dataclasses import dataclass
from itertools import islice
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class Instance:
    warehouses: pd.DataFrame  # warehouse, capacity, fixed_cost
    customers: pd.DataFrame  # customer, demand
    # customer, warehouse, cost: of supplying all demand of the customer from there
    costs: pd.DataFrame


def read(path: Path, capacity: float | None = None) -> Instance:
    """Read a file.

    Some files contain the word "capacity" instead of a number, so that they can be used
    with several values. For these, pass the capacity of each warehouse. Without it, the
    capacities are missing (NaN).
    """
    words = path.read_text().split()
    if "capacity" in words:
        value = "nan" if capacity is None else str(capacity)
        words = [value if word == "capacity" else word for word in words]
    elif capacity is not None:
        raise ValueError(f"{path.name} already contains capacities")

    m, n = int(words[0]), int(words[1])
    if len(words) != 2 + 2 * m + n * (1 + m):
        raise ValueError(f"{path.name} doesn't match its header")
    numbers = map(float, words[2:])
    warehouses = [(i, next(numbers), next(numbers)) for i in range(1, m + 1)]
    customers, costs = [], []
    for j in range(1, n + 1):
        customers.append((j, next(numbers)))
        costs.extend((j, i, cost) for i, cost in enumerate(islice(numbers, m), start=1))

    return Instance(
        warehouses=pd.DataFrame(
            warehouses, columns=["warehouse", "capacity", "fixed_cost"]
        ),
        customers=pd.DataFrame(customers, columns=["customer", "demand"]),
        costs=pd.DataFrame(costs, columns=["customer", "warehouse", "cost"]),
    )
