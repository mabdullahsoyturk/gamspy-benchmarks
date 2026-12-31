"""Read OR-Library p-median files into DataFrames.

A file has a network. The distance between two vertices is the length of the shortest
path between them.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    p: int  # number of medians
    vertices: list[int]
    distances: pd.DataFrame  # customer, median, distance


def load(name: str) -> Data:
    """Load an instance by name, such as pmed1."""
    path = instances.locate(HERE, name)
    n, edge_count, p, *numbers = map(int, path.read_text().split())
    if len(numbers) != 3 * edge_count:
        raise ValueError(f"{path.name} doesn't match its header")

    lengths = np.full((n, n), np.inf)
    np.fill_diagonal(lengths, 0)
    # Some edges are listed more than once. OR-Library says that the last one counts.
    for i, j, length in np.reshape(numbers, (-1, 3)):
        lengths[i - 1, j - 1] = lengths[j - 1, i - 1] = length
    distances = find_shortest_paths(lengths)
    if np.isinf(distances).any():
        raise ValueError(f"The network in {path.name} is not connected")

    vertices = list(range(1, n + 1))
    return Data(
        p=p,
        vertices=vertices,
        distances=pd.DataFrame(
            {
                "customer": np.repeat(vertices, n),
                "median": np.tile(vertices, n),
                "distance": distances.ravel(),
            }
        ),
    )


def find_shortest_paths(lengths: np.ndarray) -> np.ndarray:
    """Return the shortest distance between all vertices (Floyd's algorithm)."""
    distances = lengths.copy()
    for k in range(len(distances)):
        # A path from i to j can become shorter by going through k.
        through_k = distances[:, [k]] + distances[[k], :]
        distances = np.minimum(distances, through_k)
    return distances


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.vertices), data.p)
