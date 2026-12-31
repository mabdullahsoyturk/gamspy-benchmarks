"""Data of the robot arm problem.

COPS has no instance files. It defines one movement, and an instance is the number of
intervals that the time is divided into.
"""

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Data:
    intervals: int
    arm: float = 5  # length of the arm
    # Position at the start and the end: how far the arm reaches out from its pivot, its
    # horizontal angle, and its angle from the vertical direction
    start: dict[str, float] = field(
        default_factory=lambda: {"reach": 4.5, "turn": 0, "tilt": math.pi / 4}
    )
    end: dict[str, float] = field(
        default_factory=lambda: {
            "reach": 4.5,
            "turn": 2 * math.pi / 3,
            "tilt": math.pi / 4,
        }
    )


def load(intervals: str | int) -> Data:
    """Load the problem with the given number of intervals, such as 200."""
    return Data(intervals=int(intervals))
