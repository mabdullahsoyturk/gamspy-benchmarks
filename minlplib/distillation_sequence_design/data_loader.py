"""Data of the distillation sequence design problem.

The numbers are from the file `Conventional.gms` of J. A. Caballero and I. E.
Grossmann on minlp.org.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    components: pd.DataFrame  # from the most to the least volatile
    feed: float = 2  # hundreds of kmol in an hour
    reflux: float = 1.2  # vapor in a column divided by the smallest possible vapor
    recovery: float = 0.98  # share of a component that ends on the right side
    liquid_density: float = 810  # kg/m3
    pressure: float = 0.5  # atm
    temperature: float = 85.122 + 273  # K
    hours: float = 8000  # in a year
    steam_price: float = 5.09  # $/GJ
    water_price: float = 0.19  # $/GJ
    heat_factor: float = 2  # the source multiplies the heat by the feed once more
    exchanger_cost: float = 15000  # $, twice for each column
    tray_factor: float = 2  # trays divided by the smallest possible number
    gas_constant: float = 0.082  # atm m3 / (kmol K)
    # The largest flow through 1 m2 in kg/h is this times the square root of the
    # product of both densities.
    speed_factor: float = 0.6 * 329 * 0.8
    tray_height: float = 0.6  # m
    extra_height: float = 4  # m
    # Cost of the shell: factor * (cost for each m3 * volume + fixed cost)
    shell_factor: float = 4.22
    shell_volume: float = 603.8
    shell_fixed: float = 5307
    # Cost of a tray: factor * polynomial of the area
    tray_cost_factor: float = 1.2
    tray_cost: tuple[float, ...] = (571.1, 406.8, 22.83)


def load() -> Data:
    return Data(
        components=pd.DataFrame(
            {
                "volatility": [10.5, 4.04, 1.76, 1.31, 1],
                "share": [0.3, 0.2, 0.1, 0.2, 0.2],
                "weight": [78, 92, 106, 104, 118],  # g/mol
                "heat": [30.77, 33.19, 35.58, 36.83, 38.30],  # kJ/mol to evaporate
            },
            ["A", "B", "C", "D", "E"],
        )
    )
