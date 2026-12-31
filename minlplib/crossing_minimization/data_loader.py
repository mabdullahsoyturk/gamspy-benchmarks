"""Data of the bipartite crossing minimization problem.

`edges.csv` has all edges of each graph. The nodes of each layer are numbered from 1.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"

NODES = {"edgecross10-010": 10, "edgecross20-040": 20}


@dataclass(frozen=True)
class Data:
    nodes: int  # in each layer
    edges: list[tuple[int, int]]  # node in the top layer and node in the bottom layer


def load(name: str = "edgecross10-010") -> Data:
    edges = pd.read_csv(DATA / "edges.csv", index_col="instance").loc[name]
    return Data(NODES[name], list(edges.itertuples(index=False, name=None)))
