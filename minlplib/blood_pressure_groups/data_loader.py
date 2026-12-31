"""Data of measured blood pressures.

The numbers are from the model `like` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    people: pd.Series  # number of people for each blood pressure
    groups: int
    smallest_share: float  # part of the people in a group
    smallest_deviation: float  # standard deviation in a group


def load(smallest_deviation: float = 2.5) -> Data:
    """Load the only instance.

    The pressures were measured in steps of 5, so a group can't be narrower than half a
    step. The source has 0.1 instead.
    """
    pressures = [*range(95, 246, 5), 260]
    pressures.remove(100)
    people = [1, 1, 4, 4, 15, 15, 15, 13, 21, 12, 17, 4, 20, 8, 17]
    people += [8, 6, 6, 7, 4, 3, 3, 8, 1, 6, 0, 5, 1, 7, 1, 2]
    return Data(
        people=pd.Series(people, index=pressures),
        groups=3,
        smallest_share=0.1,
        smallest_deviation=smallest_deviation,
    )
