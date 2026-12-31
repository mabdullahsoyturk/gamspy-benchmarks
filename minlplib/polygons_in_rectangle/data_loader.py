"""Data of the problem of cutting circles and polygons.

The numbers are from tables 4 and 5 of Kallrath's paper and the text below them. The
paper doesn't list the corners of the polygon of `kall_circlespolygons_c3p1b`. We use
the one of `kall_circlespolygons_c1p5b`, which has the same area.
"""

from dataclasses import dataclass
from math import pi

type Points = list[tuple[float, float]]


@dataclass(frozen=True)
class Data:
    radii: list[float]  # of the circles
    polygons: list[Points]  # corners of each polygon, in order
    plate: tuple[float, float]  # largest width and length

    @property
    def area(self) -> float:
        """Return the area of all objects."""
        circles = sum(pi * radius**2 for radius in self.radii)
        return circles + sum(compute_area(corners) for corners in self.polygons)


def compute_area(corners: Points) -> float:
    """Return the area of a polygon."""
    following = [*corners[1:], corners[0]]
    twice = sum(
        x * next_y - next_x * y
        for (x, y), (next_x, next_y) in zip(corners, following, strict=True)
    )
    return abs(twice) / 2


def move_to_middle(corners: Points) -> Points:
    """Return the corners with their average at (0, 0)."""
    middle_x, middle_y = (
        sum(column) / len(corners) for column in zip(*corners, strict=True)
    )
    return [(x - middle_x, y - middle_y) for x, y in corners]


def rectangle(width: float, height: float) -> Points:
    return [(0, 0), (0, height), (width, height), (width, 0)]


HOUSE = [(0, 0), (0, 1), (0.5, 1.5), (1, 1.5), (1.5, 1), (1.5, 0)]
SIX_CIRCLES = [1.2, 0.6, 0.8, 1.7, 1.3, 0.5]

INSTANCES = {
    "kall_circlespolygons_c1p11": Data([0.5], [rectangle(0.15, 0.1)], (4, 8)),
    "kall_circlespolygons_c1p12": Data([0.5], [rectangle(0.75, 0.5)], (4, 8)),
    "kall_circlesrectangles_c1r13": Data([0.5], [rectangle(1.5, 1)], (2.5, 3)),
    "kall_circlespolygons_c1p5b": Data([1.2], [HOUSE] * 5, (4, 8)),
    "kall_circlespolygons_c1p6a": Data([1.2], [HOUSE] * 6, (4, 8)),
    "kall_circlespolygons_c3p1b": Data([1.2, 0.6, 0.8], [HOUSE], (4, 8)),
    "kall_circlesrectangles_c6r1": Data(SIX_CIRCLES, [rectangle(0.8, 0.5)], (4, 9)),
}


def load(name: str = "kall_circlespolygons_c1p11") -> Data:
    return INSTANCES[name]
