"""Data of the periodic scheduling problem.

The numbers are from the files `MTG_EX2.gms`, `MTG_EX5.gms` and
`MTG_EX6.gms` of P. M. Castro and A. Q. Novais on minlp.org.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    products: pd.DataFrame  # price and least demand in an hour
    max_rate: pd.DataFrame  # of each product (row) in each stage (column)
    changeover: pd.Series  # hours, by stage, product before and product after
    changeover_cost: pd.Series  # for each hour, by the product before
    tank_cost: float  # for each kg that a tank between two stages can hold
    storage_cost: float  # for keeping one kg of a final product for an hour
    min_cycle: float  # hours
    max_cycle: float


NAMES = ["multiplants_mtg2", "multiplants_mtg5", "multiplants_mtg6"]


def load(name: str = "multiplants_mtg2") -> Data:
    if name == "multiplants_mtg2":
        return make(
            price=[4, 1.5, 6.5, 3],
            demand=[60, 54, 500, 45],
            max_rate=[[1170, 1120], [1340, 1290], [1340, 1340], [1210, 1160]],
            changeover=[
                [[0, 10, 10, 10], [10, 0, 1, 4], [10, 1, 0, 4], [10, 4, 4, 0]],
                [[0, 3, 3, 12], [3, 0, 1, 12], [3, 1, 0, 12], [12, 12, 12, 0]],
            ],
            changeover_cost=[760, 760, 760, 760],
            cycle=(400, 800),
        )
    if name == "multiplants_mtg5":
        return make(
            price=[4, 1.5, 6.5],
            demand=[150, 250, 500],
            max_rate=[[1170, 1120, 1120], [1340, 1290, 1860], [1340, 1340, 1340]],
            changeover=[
                [[0, 10, 10], [10, 0, 1], [10, 1, 0]],
                [[0, 3, 3], [3, 0, 1], [3, 1, 0]],
                [[0, 2, 2], [2, 0, 1], [2, 1, 0]],
            ],
        )
    if name == "multiplants_mtg6":
        return make(
            price=[4, 1.5, 6.5, 3],
            demand=[150, 250, 500, 50],
            max_rate=[
                [1170, 1120, 1120],
                [1340, 1290, 1860],
                [1340, 1340, 1340],
                [1210, 1160, 1420],
            ],
            changeover=[
                [[0, 10, 10, 10], [10, 0, 1, 4], [10, 1, 0, 4], [10, 4, 4, 0]],
                [[0, 3, 3, 12], [3, 0, 1, 12], [3, 1, 0, 12], [12, 12, 12, 0]],
                [[0, 2, 2, 8], [2, 0, 1, 8], [2, 1, 0, 8], [8, 8, 8, 0]],
            ],
        )
    raise ValueError(f"Unknown instance: {name}")


def make(
    price: list[float],
    demand: list[float],
    max_rate: list[list[float]],
    changeover: list[list[list[float]]],
    changeover_cost: list[float] | None = None,
    tank_cost: float = 0.1218,
    cycle: tuple[float, float] = (200, 600),
) -> Data:
    products = list("ABCD")[: len(price)]
    hours = {
        (stage, before, after): changeover[stage - 1][row][column]
        for stage in range(1, len(changeover) + 1)
        for row, before in enumerate(products)
        for column, after in enumerate(products)
        if before != after
    }
    return Data(
        products=pd.DataFrame({"price": price, "demand": demand}, products),
        max_rate=pd.DataFrame(max_rate, products, range(1, len(changeover) + 1)),
        changeover=pd.Series(hours),
        changeover_cost=pd.Series(
            changeover_cost or [760, 750, 770, 760][: len(price)], products
        ),
        tank_cost=tank_cost,
        storage_cost=0.00406,
        min_cycle=cycle[0],
        max_cycle=cycle[1],
    )
