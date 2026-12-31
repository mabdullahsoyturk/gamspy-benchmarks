"""Read TSPLIB sequential ordering files into DataFrames.

The instance example is a small one that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances, tsplib

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    nodes: list[int]  # the first one is the start and the last one is the end
    before: pd.DataFrame  # from, to: node "from" must be visited before node "to"
    steps: pd.DataFrame  # from, to, cost: steps that can be a part of a path


def load(name: str) -> Data:
    """Load an instance by name, such as ESC12."""
    return convert(read_matrix(name))


def read_matrix(name: str) -> np.ndarray:
    if name == "example":
        path = HERE / "data" / "example.sop"
    else:
        path = instances.locate(HERE, name)
    return tsplib.read(path).distance_matrix()


def convert(matrix: np.ndarray) -> Data:
    """Find the rules and the possible steps in a matrix of costs."""
    n = len(matrix)
    # A cost of -1 from i to j means that j must be visited before i.
    before = (matrix == -1).T
    before[0, 1:] = True
    before[:-1, -1] = True
    # If i is before k, and k is before j, then i is before j.
    for k in range(n):
        before |= np.outer(before[:, k], before[k])
    if before.diagonal().any():
        raise ValueError("The rules contradict each other.")

    # A step from i to j isn't possible if j is before i, or if a node is between them.
    between = before.astype(int) @ before > 0
    possible = ~before.T & ~between & ~np.eye(n, dtype=bool)
    steps = to_table(possible)
    steps["cost"] = matrix[possible]
    return Data(list(range(1, n + 1)), to_table(before), steps)


def to_table(pairs: np.ndarray) -> pd.DataFrame:
    return pd.DataFrame(np.argwhere(pairs) + 1, columns=["from", "to"])


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.nodes), len(data.before), len(data.steps))
