"""Data of the carton cutting stock problem.

The numbers are from the files `MINLP-7-orders.txt` and `MINLP-9-orders.txt` of
M. A. Rodriguez and A. Vecchietti on minlp.org.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
LAYERS = ["outer", "middle", "inner"]
# Weight of the paper in kg for each m2, and its price for each kg
WEIGHT = {"O1": 0.110, "O2": 0.130, "K1": 0.115}
PRICE = {"O1": 1.17, "O2": 1.17, "K1": 1.5}
# The middle layer is a wave, so it needs more paper.
PAPER = {"outer": 1, "middle": 1.5, "inner": 1}
# Orders that can't be cut together although their board is the same
APART = {"carton7": [], "carton9": [("5", "9")]}


@dataclass(frozen=True)
class Data:
    orders: pd.DataFrame  # boxes, and length and width of the board for one box in mm
    waste_cost: pd.Series  # of one m2 of board in each pattern
    allowed: list[tuple[str, str]]  # orders and patterns that fit
    apart: list[tuple[str, str]]  # orders that can't be cut together
    paper_widths: tuple[int, ...] = (1000, 1100, 1200, 1300, 1400, 1500)  # mm
    pattern_cost: float = 10
    most_pieces: int = 4  # next to each other
    most_orders: int = 2  # in one pattern
    min_waste: float = 20  # mm
    max_waste: float = 200
    min_run: float = 500  # m
    max_run: float = 2000
    extra: float = 0.5  # share of boxes that can be made in addition


def load(name: str = "carton7") -> Data:
    if name not in APART:
        raise ValueError(f"Unknown instance: {name}")
    number = name.removeprefix("carton")
    orders = pd.read_csv(DATA / f"orders{number}.csv", dtype={"order": str})
    patterns = pd.read_csv(
        DATA / f"patterns{number}.csv", dtype={"pattern": str, "allowed_orders": str}
    )
    orders = orders.set_index("order")
    patterns = patterns.set_index("pattern").fillna("")
    board = orders[LAYERS].agg("-".join, axis=1)
    different = [
        (first, second)
        for first in orders.index
        for second in orders.index
        if int(first) < int(second) and board[first] != board[second]
    ]
    return Data(
        orders=orders,
        waste_cost=sum(
            PAPER[layer] * patterns[layer].map(WEIGHT) * patterns[layer].map(PRICE)
            for layer in LAYERS
        ),
        allowed=[
            (order, pattern)
            for pattern, names in patterns["allowed_orders"].items()
            for order in names.split()
        ],
        apart=different + APART[name],
    )
