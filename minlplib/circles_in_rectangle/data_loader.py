"""Data of the circle cutting problem.

An instance only has the radii of the circles and the largest plate. The numbers are
from the tables 1 to 3 of Kallrath's paper.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    radii: list[float]
    plate: tuple[float, float]  # largest width and length


INSTANCES = {
    "kall_congruentcircles_c31": Data([0.5] * 3, (4, 8)),
    "kall_congruentcircles_c32": Data([0.5] * 3, (2, 2.5)),
    "kall_congruentcircles_c41": Data([0.5] * 4, (1, 4)),
    "kall_congruentcircles_c51": Data([0.5] * 5, (4, 8)),
    "kall_congruentcircles_c72": Data([0.5] * 7, (2, 6)),
    "kall_circles_c6a": Data([0.5] * 6 + [0.7], (2.9, 8)),
    "kall_circles_c8a": Data([0.5] * 8 + [0.7], (2.1, 8)),
    "kall_diffcircles_5b": Data([1.2, 0.6, 0.8, 1.7, 0.5], (5, 18)),
}


def load(name: str = "kall_congruentcircles_c31") -> Data:
    return INSTANCES[name]
