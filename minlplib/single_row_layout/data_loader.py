"""Data of the single-row facility layout problem.

`lengths.csv` has the length of each department, and `weights.csv` has the weight of
each pair. A pair that isn't listed has a weight of 0.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    lengths: pd.Series  # one row for each department
    weights: pd.DataFrame  # one row for each pair


def load(name: str = "faclay20h") -> Data:
    lengths = pd.read_csv(DATA / "lengths.csv", index_col="instance").loc[name]
    weights = pd.read_csv(DATA / "weights.csv", index_col="instance").loc[name]
    return Data(
        lengths=lengths.set_index("department")["length"],
        weights=weights.reset_index(drop=True),
    )
