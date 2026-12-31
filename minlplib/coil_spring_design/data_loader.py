"""Data of the coil spring design problem.

The numbers are from the model `spring` in the GAMS Model Library. Only the largest
number of coils is from the instance `spring` of MINLPLib. There is only one instance.
Lengths are in inches and forces in pounds.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    wires: list[float]  # diameters of the wires that can be bought
    max_coils: int  # most active coils
    preload: float  # force on the spring at rest
    max_load: float  # largest force on the spring
    max_deflection: float  # most deflection under the preload
    stroke: float  # least deflection between the preload and the largest force
    max_length: float  # longest spring without a load
    max_diameter: float  # largest outer diameter of the spring
    max_stress: float  # largest shear stress in the wire, in pounds per square inch
    shear_modulus: float  # stiffness of the steel, in pounds per square inch


def load() -> Data:
    """Load the only instance."""
    return Data(
        wires=[
            *(0.207, 0.225, 0.244, 0.263, 0.283, 0.307),
            *(0.331, 0.362, 0.394, 0.4375, 0.5),
        ],
        max_coils=100,
        preload=300,
        max_load=1000,
        max_deflection=6,
        stroke=1.25,
        max_length=14,
        max_diameter=3,
        max_stress=189_000,
        shear_modulus=11_500_000,
    )
