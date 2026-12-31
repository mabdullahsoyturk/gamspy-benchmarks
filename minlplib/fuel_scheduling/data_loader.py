"""Data of the fuel scheduling problem.

The numbers are from the model `fuel` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    demand: pd.Series  # power that the customers need in each period, in MW
    # Oil unit
    oil_unit_min: float  # least power while the unit runs, in MW
    oil_unit_max: float  # most power, in MW
    oil_fixed: float  # oil burned in a period in which the unit runs
    oil_linear: float  # oil burned for each MW
    oil_quadratic: float  # oil burned for each MW^2
    # Oil tank
    first_stock: float  # oil in the tank at the start
    delivery: float  # oil delivered in each period
    tank_size: float  # most oil in the tank
    last_stock: float  # least oil in the tank at the end
    # Other units together
    other_min: float  # least power, in MW
    other_max: float  # most power, in MW
    other_fixed: float  # cost of a period
    other_linear: float  # cost of each MW
    other_quadratic: float  # cost of each MW^2


def load() -> Data:
    """Load the only instance."""
    return Data(
        demand=pd.Series([400, 900, 700], index=["period 1", "period 2", "period 3"]),
        oil_unit_min=100,
        oil_unit_max=500,
        oil_fixed=50,
        oil_linear=1,
        oil_quadratic=0.005,
        first_stock=3000,
        delivery=500,
        tank_size=4000,
        last_stock=2000,
        other_min=50,
        other_max=700,
        other_fixed=300,
        other_linear=6,
        other_quadratic=0.0025,
    )
