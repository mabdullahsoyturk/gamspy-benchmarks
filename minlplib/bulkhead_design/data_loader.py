"""Data of the bulkhead design problem.

The numbers are from the model `ship` in the GAMS Model Library, as in the instance
`shiporig`. Lengths are in centimeters and weights in kilograms.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    length: pd.Series  # height of each panel, from the top to the bottom
    water_above: float  # height of the water above the top panel
    water_density: float
    steel_density: float
    max_stress: float  # largest bending stress, per square centimeter
    plate_factor: float  # factor of the classification society for the plate thickness
    flange_effectiveness: float  # part of the flange that helps against bending
    corrosion: float  # extra thickness for rust
    min_thickness: float
    width: float  # width of the bulkhead


def load() -> Data:
    """Load the only instance."""
    return Data(
        length=pd.Series({"top": 495, "middle": 385, "bottom": 315}),
        water_above=250,
        water_density=0.001,
        steel_density=0.0078,
        max_stress=1200,
        plate_factor=3.9 * 1.05e-4,
        flange_effectiveness=0.8,
        corrosion=0.2,
        min_thickness=1.05,
        width=500,
    )
