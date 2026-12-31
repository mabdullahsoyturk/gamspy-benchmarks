"""Data of the delay-constrained routing problem.

The numbers are from the file `ampl_BigM_data7.dat` of H. Hijazi, P. Bonami,
G. Cornuéjols and A. Ouorou on minlp.org.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    links: pd.DataFrame  # capacity, and cost for each unit of traffic
    demands: pd.DataFrame  # amount and longest allowed delay
    paths: pd.DataFrame  # demand, path and its links


def load() -> Data:
    paths = pd.read_csv(DATA / "paths.csv", dtype=str)
    return Data(
        links=pd.read_csv(DATA / "links.csv", index_col="link"),
        demands=pd.read_csv(DATA / "demands.csv", index_col="demand"),
        paths=paths.assign(links=paths["links"].str.split()),
    )
