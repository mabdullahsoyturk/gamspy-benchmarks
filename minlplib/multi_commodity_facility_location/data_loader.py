"""Data of the multi-commodity facility location problem.

The numbers are from the files `facility1.dat`, `facility2.dat` and `facility3.dat` of
the MINOPT Model Library. The instances of MINLPLib are the same problems.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
PRODUCTS = ["product-1", "product-2"]


@dataclass(frozen=True)
class Data:
    supply: pd.DataFrame  # one row for each factory, one column for each product
    demand: pd.DataFrame  # one row for each customer, one column for each product
    warehouses: pd.DataFrame  # one row for each warehouse
    shipping_cost: pd.DataFrame  # one row for each factory, warehouse and customer
    exponent: float  # of the amount that goes through a warehouse, in its cost


def load(name: str) -> Data:
    """Load fac1, fac2 or fac3. The last two only differ in the exponent."""
    if name == "fac1":
        file = "shipping_small.csv"
        supply = [[100, 200], [150, 120]]
        demand = [[120, 140], [130, 180]]
        warehouses = [(2000, 50, 50, 2500), (2500, 70, 50, 3200)]
    elif name in ("fac2", "fac3"):
        file = "shipping_large.csv"
        supply = [[60, 60]] * 3
        demand = [[60, 60]] * 3
        warehouses = [
            (2481400, 276.28, 50, 2749.5),
            (2156460, 792.912, 50, 2872.94),
            (2097730, 991.679, 50, 2508.06),
        ]
    else:
        raise ValueError(f"Unknown instance: {name}")

    def number(kind: str, rows: list) -> list[str]:
        return [f"{kind}-{position}" for position in range(1, len(rows) + 1)]

    return Data(
        supply=pd.DataFrame(supply, number("factory", supply), PRODUCTS),
        demand=pd.DataFrame(demand, number("customer", demand), PRODUCTS),
        warehouses=pd.DataFrame(
            warehouses,
            number("warehouse", warehouses),
            ["fixed_cost", "handling_cost", "least", "most"],
        ),
        shipping_cost=pd.read_csv(
            DATA / file, index_col=["factory", "warehouse", "customer"]
        ),
        exponent=2 if name == "fac3" else 2.5,
    )
