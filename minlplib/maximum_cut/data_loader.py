"""Data of the maximum cut problem.

`edges.csv` has all edges of each graph with their weights. The graphs are grids whose
opposite sides are connected.
"""

from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"

# Names on MINLPLib and in the Biq Mac library
FILES = {
    "t2g10_5555": "t2g10_5555",
    "toroidal2g20_5555": "t2g20_5555",
    "toroidal3g7_6666": "t3g7_6666",
}


@dataclass(frozen=True)
class Data:
    edges: pd.DataFrame  # one row for each edge
    squares: list[tuple[str, str]]  # cycle of four edges, and an edge in it


def find_squares(edges: pd.DataFrame) -> list[tuple[str, str]]:
    """Return all cycles of four edges."""
    names: dict[tuple[int, int], str] = {}
    neighbors: dict[int, set[int]] = {}
    for edge in edges.itertuples():
        for one, other in ((edge.first, edge.second), (edge.second, edge.first)):
            names[one, other] = edge.Index
            neighbors.setdefault(one, set()).add(other)
    squares = set()
    for node, around in neighbors.items():
        for left, right in combinations(sorted(around), 2):
            for corner in (neighbors[left] & neighbors[right]) - {node}:
                squares.add(
                    frozenset(
                        names[pair]
                        for pair in (
                            (node, left),
                            (left, corner),
                            (corner, right),
                            (right, node),
                        )
                    )
                )
    rows = sorted(sorted(square) for square in squares)
    return [
        (f"square-{number}", edge)
        for number, square in enumerate(rows, start=1)
        for edge in square
    ]


def load(name: str = "t2g10_5555") -> Data:
    edges = pd.read_csv(DATA / "edges.csv", index_col="instance").loc[FILES[name]]
    edges.index = [f"edge-{number}" for number in range(1, len(edges) + 1)]
    return Data(edges, find_squares(edges))
