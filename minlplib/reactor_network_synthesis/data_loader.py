"""Data of the reactor network problem.

The numbers are from the test problems `ex8.3.2`, `ex8.3.9` and `ex8.3.13` of the
handbook of Floudas et al. MINLPLib has the same problems.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    feeds: pd.DataFrame  # flow and concentration of each component, for each feed
    reactions: pd.DataFrame  # speed factor and activation energy of each reaction
    change: pd.DataFrame  # molecules made or used in each reaction (column)
    exponent: pd.DataFrame  # of each concentration in the speed of each reaction
    product: str  # component that is wanted
    product_value: float = 1  # for a concentration of 1
    volume_cost: float = 0  # for a volume of 1
    total_volume: float | None = None  # of all reactors, if it is given
    temperatures: tuple[float, float] | None = None  # least and highest, in kelvin
    reactors: int = 5
    most_flow: float = 1000
    most_volume: float = 10000


def load(name: str = "ex8_3_9") -> Data:
    """Load ex8_3_2, ex8_3_9 or ex8_3_13."""
    if name == "ex8_3_2":
        # A -> B -> C and 2 A -> D
        components, reactions = ["A", "B", "C", "D"], ["1", "2", "3"]
        feeds = [[100, 0.58, 0, 0, 0]]
        factors = [[10, 0], [1, 0], [0.5, 0]]
        change = [[-1, 0, -2], [1, -1, 0], [0, 1, 0], [0, 0, 1]]
        exponent = [[1, 0, 2], [0, 1, 0], [0, 0, 0], [0, 0, 0]]
        others = {"product": "B"}
    elif name == "ex8_3_9":
        # A + B -> 2 B
        components, reactions = ["A", "B"], ["1"]
        feeds = [[100, 0.45, 0.55]]
        factors = [[1, 0]]
        change = [[-1], [1]]
        exponent = [[1], [1]]
        others = {"product": "B", "total_volume": 100}
    elif name == "ex8_3_13":
        # A + B -> C and A + B -> D
        components, reactions = ["A", "B", "C", "D"], ["1", "2"]
        feeds = [[50, 1, 0, 0, 0], [50, 0, 1, 0, 0]]
        factors = [[5.4e7, 19138], [3.6e5, 9569]]
        change = [[-1, -1], [-1, -1], [1, 0], [0, 1]]
        exponent = [[1, 0.5], [0.3, 1.8], [0, 0], [0, 0]]
        others = {
            "product": "C",
            "product_value": 100,
            "volume_cost": 1,
            "temperatures": (300, 800),
        }
    else:
        raise ValueError(f"Unknown instance: {name}")
    return Data(
        feeds=pd.DataFrame(
            feeds,
            [f"feed-{number}" for number in range(1, len(feeds) + 1)],
            ["flow", *components],
        ),
        reactions=pd.DataFrame(factors, reactions, ["factor", "activation_energy"]),
        change=pd.DataFrame(change, components, reactions),
        exponent=pd.DataFrame(exponent, components, reactions),
        **others,
    )
