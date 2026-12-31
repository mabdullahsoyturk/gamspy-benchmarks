"""Data of the Goddard rocket problem.

COPS has no instance files. It defines one rocket, and an instance is the number of
intervals that the time is divided into. The units are chosen so that the radius of the
earth, the mass of the rocket at the start and the gravity on the ground are all 1.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    intervals: int
    ground: float = 1  # altitude at the start, from the center of the earth
    full: float = 1  # mass at the start
    empty: float = 0.6  # mass at the end, without fuel
    gravity: float = 1  # gravity on the ground
    max_thrust: float = 3.5
    drag: float = 310  # air resistance on the ground, at a speed of 1
    thinning: float = 500  # how fast the air gets thinner with the altitude
    exhaust: float = 0.5  # thrust from burning one unit of fuel per time


def load(intervals: str | int) -> Data:
    """Load the problem with the given number of intervals, such as 400."""
    return Data(intervals=int(intervals))
