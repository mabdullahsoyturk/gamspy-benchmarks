"""Data of the reactor scheduling and control problem.

The numbers are from the file `caso-1-sc-v2.gms` of A. Flores-Tlacuahuac and I. E.
Grossmann on minlp.org.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    products: pd.DataFrame
    volume: float = 5000  # of the reactor in l
    feed: float = 1  # concentration in mol/l
    reaction_rate: float = 2  # l2/(mol2 h)
    max_flow: float = 5000  # l/h during a change
    change_cost: float = 10  # factor for the distance from the next product
    min_change: float = 5  # hours
    max_cycle: float = 6000  # hours
    elements: int = 20  # equal parts of each change

    # Radau collocation with three points: their places in an element, and the
    # integral of the polynomial of each point (row) up to each point (column)
    points: tuple[float, ...] = (0.15505102572168, 0.64494897427832, 1)
    weights: tuple[tuple[float, ...], ...] = (
        (0.19681547722366, 0.39442431473909, 0.37640306270047),
        (-0.06553542585020, 0.29207341166523, 0.51248582618842),
        (0.02377097434822, -0.04154875212600, 0.11111111111111),
    )


def load() -> Data:
    return Data(
        products=pd.DataFrame(
            {
                "demand": [3, 8, 10, 10, 10],  # kg/h
                "price": [200, 150, 130, 125, 120],  # $/kg
                "storage_cost": [1, 1.5, 1.8, 2, 1.7],
                "flow": [10, 100, 400, 1000, 2500],  # l/h
                "concentration": [0.0967, 0.2, 0.3032, 0.393, 0.5],  # mol/l
            },
            ["A", "B", "C", "D", "E"],
        )
    )
