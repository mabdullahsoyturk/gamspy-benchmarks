"""Data of the shared protection network problem.

The numbers are from the file `sp1-pacbell.mod` of P. Belotti on minlp.org.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    links: pd.DataFrame  # start, end and cost of a unit of capacity in one direction
    demands: pd.DataFrame  # start, end and amount


def load() -> Data:
    text = {"start": str, "end": str}
    return Data(
        links=pd.read_csv(DATA / "links.csv", dtype=text),
        demands=pd.read_csv(
            DATA / "demands.csv", dtype=text | {"demand": str}
        ).set_index("demand"),
    )
