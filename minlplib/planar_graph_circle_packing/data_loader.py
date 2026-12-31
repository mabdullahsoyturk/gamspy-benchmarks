"""Data of a planar graph.

The numbers are from the model `tricp` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

# Neighbors of each node that have a larger number
NEIGHBORS = {
    0: [1, 2, 3, 5, 6, 7, 9, 11, 19],
    1: [2, 3],
    2: [3, 4, 7],
    3: [4, 5],
    4: [5, 6, 7],
    5: [6],
    6: [7, 8, 10, 11],
    7: [8, 9],
    8: [9, 10],
    9: [10, 11, 12, 13, 14, 15, 18, 19],
    10: [11],
    11: [12, 13, 14, 16, 17, 19],
    12: [13],
    13: [14],
    14: [15, 16],
    15: [16, 17, 18],
    16: [17],
    17: [18, 19],
    18: [19],
}


@dataclass(frozen=True)
class Data:
    nodes: list[int]
    edges: list[tuple[int, int]]  # the smaller number comes first
    corners: dict[int, tuple[float, float]]  # positions of the three outer nodes
    smallest_radius: float


def load() -> Data:
    """Load the only instance."""
    return Data(
        nodes=list(range(20)),
        edges=[(i, j) for i, others in NEIGHBORS.items() for j in others],
        corners={0: (10, 10), 9: (15, 20), 19: (20, 10)},
        smallest_radius=0.001,
    )
