"""Data of the gear train design problem.

The numbers are from the model `gear` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    ratio: float  # speed of the driven shaft divided by that of the driving shaft
    min_teeth: int  # least number of teeth of a gear
    max_teeth: int  # most teeth of a gear


def load() -> Data:
    """Load the only instance."""
    return Data(ratio=1 / 6.931, min_teeth=12, max_teeth=60)
