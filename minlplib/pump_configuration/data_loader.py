"""Data of the pump configuration problem.

The numbers are from the model `pump` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    pumps: pd.DataFrame  # one row for each type of pump
    flow: float  # that all pumps have to move
    pressure: float  # that they have to add
    full_speed: float  # fastest rotation of a pump
    most_lines: int  # of the same type, in parallel
    most_in_series: int  # pumps in a line


def load() -> Data:
    """Load the only instance."""
    return Data(
        pumps=pd.DataFrame(
            {
                "fixed_cost": [6329.03, 2489.31, 3270.27],
                "power_cost": [1800, 1800, 1800],
                "most_power": [80, 25, 45],
                # Power at full speed: a + b * flow - c * flow^2
                "power_a": [19.9, 1.21, 6.52],
                "power_b": [0.161, 0.0644, 0.102],
                "power_c": [0.000561, 0.000564, 0.000232],
                # Pressure at full speed: a + b * flow - c * flow^2
                "pressure_a": [629, 215, 361],
                "pressure_b": [0.696, 2.95, 0.53],
                "pressure_c": [0.0116, 0.115, 0.00946],
            },
            index=["type-1", "type-2", "type-3"],
        ),
        flow=350,
        pressure=400,
        full_speed=2950,
        most_lines=3,
        most_in_series=3,
    )
