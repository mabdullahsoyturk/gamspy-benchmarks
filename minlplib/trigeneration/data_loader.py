"""Data of the trigeneration problem.

The numbers are from the file `Trigeneration-Max_Profit-Point_B.gms` of L. F.
Lira-Barragan, J. M. Ponce-Ortega, M. Serna-Gonzalez and M. M. El-Halwagi on
minlp.org.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    # Streams of the factory: temperatures at the start and at the end, heat for each
    # degree (kW), and how well the heat passes (film)
    hot: pd.DataFrame
    cold: pd.DataFrame
    # Other units that take or give heat, with the temperatures at both ends
    units: pd.DataFrame
    # Cost ($/kJ), emissions (t/kJ) and heating value (kJ/kg) of the fuels
    fuels: pd.DataFrame
    available: pd.DataFrame  # kg of each fuel (column) in each month (row)
    sun: pd.Series  # kJ that a square meter of the collector gets in each month
    days: pd.Series  # in each month
    stages: int = 2
    least_difference: float = 10  # degrees between the two sides of an exchanger
    steam_efficiency: float = 0.35  # power for each unit of heat in the steam cycle
    organic_efficiency: float = 0.3  # the same for the organic cycle
    chiller_efficiency: float = 0.7  # cooling for each unit of heat
    max_power: float = 5000  # kW
    steam_gain: float = 0.04  # $/kWh, price of power minus the cost of making it
    organic_gain: float = 0.025
    credit: float = 5  # $ for each t of CO2 less than with coal
    exchanger_fixed: float = 0.322 * 13000  # $ in a year
    exchanger_factor: float = 0.322 * 1000
    exchanger_exponent: float = 0.83
    cooling_cost: float = 10  # $ for a kW in a year
    solar_fixed: float = 75526.6107  # $
    solar_area: float = 40.7812064  # $/m2
    solar_running: float = 0.012 / 3600  # $/kJ


def load() -> Data:
    columns = ["start", "end", "flow", "film"]
    months = pd.read_csv(DATA / "months.csv", dtype={"month": str}).set_index("month")
    return Data(
        hot=pd.DataFrame(
            [[125, 65, 38.75, 1], [85, 25, 18.75, 0.5], [45, 25, 43.75, 1.5]],
            ["H1", "H2", "H3"],
            columns,
        ),
        cold=pd.DataFrame(
            [[35, 240, 20, 1.3], [35, 55, 36.25, 0.5]], ["C1", "C2"], columns
        ),
        units=pd.DataFrame(
            {
                "warm_end": [80, 90, 31, 40, -5, 275],
                "cool_end": [50, 30, 30, 30, -5, 274],
                "film": [0.5, 0.5, 0.8, 2.5, 2.3, 5],
            },
            ["chiller", "organic", "condenser", "water", "ice", "steam"],
        ),
        fuels=pd.read_csv(DATA / "fuels.csv").set_index("fuel"),
        available=months.drop(columns=["days", "sun"]),
        sun=months["sun"],
        days=months["days"],
    )
