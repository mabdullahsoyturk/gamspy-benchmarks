"""Data of the hydrothermal scheduling problem.

The numbers are from the model `hydro` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    demand: pd.Series  # power that the customers need in each period, in MW
    hours: float  # length of a period
    # Steam plant
    steam_min: float  # least power, in MW
    steam_max: float  # most power, in MW
    fuel_price: float  # price of a unit of heat
    fuel_fixed: float  # heat used per hour
    fuel_linear: float  # heat used per hour for each MW
    fuel_quadratic: float  # heat used per hour for each MW^2
    # Hydro plant and its reservoir, with water in acre-feet
    hydro_max: float  # most power, in MW
    loss: float  # power lost on the way to the customers, for each MW^2
    water_fixed: float  # water used per hour
    water_linear: float  # water used per hour for each MW
    inflow: float  # water that flows into the reservoir per hour
    first_volume: float  # water in the reservoir at the start
    volume_min: float  # least water in the reservoir
    volume_max: float  # most water in the reservoir


def load() -> Data:
    """Load the only instance."""
    demand = [1200, 1500, 1100, 1800, 950, 1300]
    return Data(
        demand=pd.Series(demand, index=[f"period {n}" for n in range(1, 7)]),
        hours=12,
        steam_min=150,
        steam_max=1500,
        fuel_price=1.15,
        fuel_fixed=500,
        fuel_linear=8,
        fuel_quadratic=0.0016,
        hydro_max=1000,
        loss=0.00008,
        water_fixed=330,
        water_linear=4.97,
        inflow=2000,
        first_volume=100_000,
        volume_min=60_000,
        volume_max=120_000,
    )
