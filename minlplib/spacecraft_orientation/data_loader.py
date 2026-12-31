"""Data of the spacecraft orientation problem.

The numbers are from the problem `JUNKTURN` in the CUTEst collection.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    steps: int
    time: float  # from the start to the end
    start: tuple[float, float, float, float]  # orientation, as a unit quaternion
    end: tuple[float, float, float, float]
    start_rate: tuple[float, float, float]  # turning rate around each axis
    control: tuple[float, float, float]  # effect of a torque on the turning rate
    coupling: tuple[float, float, float]  # effect of the other two turning rates


def load(steps: int = 50) -> Data:
    end = (0.43047, 0.70106, 0.0923, 0.56098)
    # The source has rounded numbers, but an orientation has a length of exactly 1.
    length = sum(part**2 for part in end) ** 0.5
    return Data(
        steps=steps,
        time=100,
        start=(1, 0, 0, 0),
        end=tuple(part / length for part in end),
        start_rate=(0.01, 0.005, 0.001),
        control=(1, 1.2, 1.0909),
        coupling=(-0.08333, -0.1, 0.18182),
    )
