"""Data of the trim loss instances.

The numbers are from the files `trimlon2.dat` to `trimlon12.dat` of MacMINLP. The number
in the name of an instance is the number of products.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    products: (
        pd.DataFrame
    )  # width and number of ordered rolls, one row for each product
    raw_width: float  # of the large rolls that are cut
    most_waste: float  # width of a large roll that may be left over
    most_rolls: int  # that are cut from a large roll next to each other
    most_repeats: int  # of a pattern
    setup_cost: pd.Series  # of the first pattern, the second one and so on


# Width of the large roll, most waste, most rolls in a pattern, most repeats, and then
# the width and the ordered number of each product.
INSTANCES = {
    "tln2": (1900, 200, 5, 15, [(460, 8), (570, 7)]),
    "tln4": (1900, 200, 5, 12, [(330, 8), (360, 7), (385, 12), (415, 11)]),
    "tln5": (2000, 200, 5, 15, [(330, 12), (360, 6), (370, 15), (415, 6), (435, 9)]),
    "tln6": (
        2200,
        100,
        5,
        16,
        [(330, 8), (360, 16), (380, 12), (430, 7), (490, 14), (530, 16)],
    ),
    "tln7": (
        3400,
        200,
        6,
        15,
        [(550, 8), (630, 11), (685, 15), (720, 5), (760, 8), (810, 12), (850, 6)],
    ),
    "tln12": (
        2100,
        100,
        5,
        48,
        [
            (350, 10),
            (450, 28),
            (550, 48),
            (650, 28),
            (700, 40),
            (740, 30),
            (800, 21),
            (840, 22),
            (910, 8),
            (960, 8),
            (1010, 9),
            (1060, 8),
        ],
    ),
}


def load(name: str = "tln4") -> Data:
    """Load an instance by its name."""
    raw_width, most_waste, most_rolls, most_repeats, products = INSTANCES[name]
    return Data(
        products=pd.DataFrame(
            products,
            index=[f"product-{number}" for number in range(1, len(products) + 1)],
            columns=["width", "ordered"],
        ),
        raw_width=raw_width,
        most_waste=most_waste,
        most_rolls=most_rolls,
        most_repeats=most_repeats,
        setup_cost=pd.Series(
            {number: number / 10 for number in range(1, len(products) + 1)}
        ),
    )
