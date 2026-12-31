"""Data of the particle control problem.

The numbers are from the problem `OPTMASS` in the CUTEst collection.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    steps: int  # in one unit of time
    speed: float  # at the start
    penalty: float  # for the speed at the end


def load(steps: int = 10) -> Data:
    return Data(steps=steps, speed=0.01, penalty=0.335)
