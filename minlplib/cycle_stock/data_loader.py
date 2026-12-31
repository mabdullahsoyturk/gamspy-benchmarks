"""Data of the cycle stock problem.

The numbers are from the model `stockcc` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    demand: list[float]  # value of the demand of each item in a year
    orders: list[int]  # possible numbers of orders in the whole time
    years: int  # length of that time
    orders_per_year: int  # most orders of all items in a year


def load() -> Data:
    """Load the only instance."""
    return Data(
        demand=[
            *(20.04, 21.72, 37.92, 54.12, 61.80, 81.24, 94.20, 119.40),
            *(171.60, 208.80, 415.27, 470.23, 1212, 1393.2, 1496.4, 1600),
            *(1702.4, 1714.5, 1870.5, 1977.8, 2647.12, 3143.82, 4173, 4347.78),
            *(4917, 5048.3, 5397.2, 6692.4, 6837.6, 8003.1, 8449.5, 9152),
            *(13236.3, 13970, 15327.6, 16368, 19765, 20470.3, 23182.2, 25026),
            *(31675.6, 56734.2, 69040.4, 75192, 97066.5, 99803.2, 105984, 106465),
        ],
        orders=[3, 6, 9, 12, 18, 36, 52, 78, 156],
        years=3,
        orders_per_year=100,
    )
