"""Data of the hang glider problem.

COPS has no instance files. It defines one flight, and an instance is the number of
intervals that the time is divided into. The report gives no units, but the numbers fit
meters, seconds and kilograms.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    intervals: int
    start_height: float = 1000
    end_height: float = 900
    # Speeds at the start and at the end of the flight
    forward: float = 13.23
    upward: float = -1.288
    # Rising warm air, which is strongest at 2.5 times its radius from the start
    updraft: float = 2.5
    radius: float = 100
    # Glider with its pilot
    mass: float = 100
    gravity: float = 9.81
    wing: float = 14  # area
    air: float = 1.13  # density
    max_lift: float = 1.4
    drag: float = 0.034  # drag without lift
    lift_drag: float = 0.069662  # more drag for lift squared


def load(intervals: str | int) -> Data:
    """Load the problem with the given number of intervals, such as 200."""
    return Data(intervals=int(intervals))
