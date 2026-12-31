"""Data of the truck and trailer problem.

The numbers are from D. Kraft's files `truck.mod` and `truck.dat`.
"""

from dataclasses import dataclass, field
from math import pi


@dataclass(frozen=True)
class Data:
    steps: int
    most_steering: float = 5 / 3
    smoothing: float = 1e-8  # cost for quick changes of the steering
    start: dict[str, float] = field(
        default_factory=lambda: {"direction": 0, "bend": 0, "x": 0, "y": 0}
    )
    end: dict[str, float] = field(
        default_factory=lambda: {
            "direction": -3 / 4 * pi,
            "bend": 0,
            "x": 1.3,
            "y": -0.3,
        }
    )


def load(steps: int = 100) -> Data:
    return Data(steps)
