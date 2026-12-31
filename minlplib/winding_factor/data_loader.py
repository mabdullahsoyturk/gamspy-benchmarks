"""Data of the winding factor problem.

The numbers are from the model `windfac` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    phases: int  # phases of the current
    max_slots: int  # most slots for each phase and pole
    shortening: int  # slots by which a coil is shorter than a pole
    min_factor: float  # least winding factor of the main wave
    harmonics: list[int]  # orders of the unwanted waves


def load() -> Data:
    """Load the only instance."""
    return Data(phases=3, max_slots=10, shortening=1, min_factor=0.8, harmonics=[3, 5])
