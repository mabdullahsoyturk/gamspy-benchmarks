"""Data of the graph partitioning problem.

`edges.csv` has all edges of each graph with their weights.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    edges: pd.DataFrame  # one row for each edge
    parts: int


def load(name: str = "graphpart_2g-0044-1601", parts: int | None = None) -> Data:
    """Load an instance, with another number of parts if there is one."""
    edges = pd.read_csv(DATA / "edges.csv", index_col="instance")
    name = name.removeprefix("graphpart_")
    if parts is None:
        parts = 1 if name == "nemhaus" else 3
    return Data(edges.loc[name].reset_index(drop=True), parts)
