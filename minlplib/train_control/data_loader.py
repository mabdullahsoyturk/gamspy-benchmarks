"""Data of the train control problem.

The numbers are from the problem `TRAINF` in the CUTEst collection.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    steps: int
    time: float  # to get to the end
    length: float  # of the track
    most_power: float  # largest force of the engine
    most_braking: float  # largest force of the brakes
    drag: tuple[float, float, float]  # constant, for the speed and for its square


def load(steps: int = 100, time: float = 1.5, length: float = 2) -> Data:
    return Data(
        steps=steps,
        time=time,
        length=length,
        most_power=10,
        most_braking=2,
        drag=(0.3, 0.14, 0.16),
    )
