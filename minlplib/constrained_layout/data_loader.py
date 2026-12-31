"""Data of the constrained layout problem.

The numbers are from the constrained layout example of Pyomo.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    rectangles: pd.DataFrame  # one row for each rectangle, with its size
    circles: pd.DataFrame  # one row for each circle, with its center and radius
    weights: pd.DataFrame  # one row for each pair of rectangles


RECTANGLES = pd.DataFrame(
    {"x": [5, 7, 3, 2, 9], "y": [6, 5, 3, 3, 7]}, index=[str(i) for i in range(1, 6)]
)
WEIGHTS = pd.DataFrame(
    [
        (1, 2, 300),
        (1, 3, 240),
        (1, 4, 210),
        (1, 5, 50),
        (2, 3, 100),
        (2, 4, 150),
        (2, 5, 30),
        (3, 4, 120),
        (3, 5, 25),
        (4, 5, 60),
    ],
    columns=["first", "second", "weight"],
)
# The second number is the radius of the second circle.
INSTANCES = {
    "clay0203": (3, 5, 2),
    "clay0204": (4, 10, 2),
    "clay0205": (5, 10, 2),
    "clay0303": (3, 5, 3),
    "clay0304": (4, 5, 3),
    "clay0305": (5, 10, 3),
}


def load(name: str = "clay0203") -> Data:
    rectangles, radius, circles = INSTANCES[name]
    return Data(
        rectangles=RECTANGLES.iloc[:rectangles],
        circles=pd.DataFrame(
            {"x": [15, 50, 30], "y": [10, 80, 50], "radius": [6, radius, 4]},
            index=["circle-1", "circle-2", "circle-3"],
        ).iloc[:circles],
        weights=WEIGHTS[WEIGHTS["second"] <= rectangles],
    )
