"""Read QAPLIB files into DataFrames.

A file lists the number of facilities, the best known total cost and two matrices. The
flows usually come first, followed by the distances.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent

# In these files, the distances come first. The matrices themselves show it. In nug14,
# for example, the first one contains the distances between the points of a grid.
DISTANCES_FIRST = {
    *("els19", "had12", "had14", "had16", "had18", "had20"),
    *("nug14", "nug16a", "nug16b", "nug17", "nug21", "nug22", "nug24"),
    *("tai12b", "tai15b"),
}


@dataclass(frozen=True)
class Data:
    facilities: list[int]
    locations: list[int]
    flows: pd.DataFrame  # from, to, flow: only flows above zero
    distances: pd.DataFrame  # from, to, distance: every ordered pair of locations


def load(name: str) -> Data:
    """Load an instance by name, such as chr12a."""
    numbers = [int(x) for x in instances.locate(HERE, name).read_text().split()]
    n, _best_known, *entries = numbers
    flow, distance = np.array(entries).reshape(2, n, n)
    if name in DISTANCES_FIRST:
        flow, distance = distance, flow
    if flow.diagonal().any() or distance.diagonal().any():
        raise ValueError(f"{name} has a flow or distance from a place to itself")

    labels = list(range(1, n + 1))
    flows = _to_records(flow, "flow")
    return Data(
        facilities=labels,
        locations=labels,
        flows=flows[flows["flow"] > 0],
        distances=_to_records(distance, "distance"),
    )


def _to_records(matrix: np.ndarray, column: str) -> pd.DataFrame:
    """Turn a matrix into one row per ordered pair of different indices."""
    row, col = np.nonzero(~np.eye(len(matrix), dtype=bool))
    return pd.DataFrame({"from": row + 1, "to": col + 1, column: matrix[row, col]})


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.facilities), len(data.flows))
