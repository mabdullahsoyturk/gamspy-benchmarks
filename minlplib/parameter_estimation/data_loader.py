"""Data of the parameter estimation problem.

The numbers are from the test problems `ex8.4.1` and `ex8.4.3` of the handbook of
Floudas et al. The instances `ex8_4_1` and `ex8_4_3` of MINLPLib are the same problems.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    points: pd.DataFrame  # measured x and y
    curve: str  # line or hyperbola
    limits: pd.DataFrame  # least and largest value of the parameters a and b
    reach: float = 0.5  # largest correction of a measured number


def load(name: str = "ex8_4_3") -> Data:
    """Load ex8_4_1 (a line) or ex8_4_3 (a hyperbola)."""
    if name == "ex8_4_1":
        curve, limits = "line", [[0, 10], [-2, 2]]
    elif name == "ex8_4_3":
        curve, limits = "hyperbola", [[1, 10], [2, 10]]
    else:
        raise ValueError(f"Unknown instance: {name}")
    return Data(
        points=pd.read_csv(DATA / f"{curve}.csv", index_col="point"),
        curve=curve,
        limits=pd.DataFrame(limits, ["a", "b"], ["least", "most"]),
    )
