"""Data of the spring control problem.

The numbers are from the problem `OPTCDEG2` in the CUTEst collection.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    steps: int
    time: float  # from the start to the end
    start: float  # distance from the point of rest
    spring: float  # force of the spring for a distance of 1
    damping: float  # force for a speed of 1
    least_speed: float
    most_force: float  # in both directions


def load(steps: int = 40) -> Data:
    return Data(
        steps=steps,
        time=20,
        start=10,
        spring=0.02,
        damping=0.05,
        least_speed=-1,
        most_force=0.2,
    )
