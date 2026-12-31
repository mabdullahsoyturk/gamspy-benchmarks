"""Data of the problem of packing ellipsoids.

The numbers are from table 3 of Kallrath's paper.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    ellipsoids: list[tuple[float, float, float]]  # half the length of the three axes
    box: tuple[float, float, float]  # largest sides


TWO = [(2, 1.5, 1), (1.5, 1, 0.7)]
THREE = [*TWO, (1, 0.8, 0.6)]

INSTANCES = {
    "kall_ellipsoids_tc02b": Data(TWO, (10, 4, 4)),
    "kall_ellipsoids_tc02c": Data([(2, 1.9, 1.8), (1, 0.95, 0.9)], (6, 4, 4)),
    "kall_ellipsoids_tc03c": Data(THREE, (20, 10, 10)),
    "kall_ellipsoids_tc05a": Data(
        [*THREE, (0.9, 0.75, 0.5), (0.8, 0.6, 0.3)], (20, 20, 20)
    ),
}


def load(name: str = "kall_ellipsoids_tc02b") -> Data:
    return INSTANCES[name]
