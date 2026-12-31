"""Data of a distillation column for benzene and toluene.

The numbers are from the model `feedtray` in the GAMS Model Library. There is only one
instance. Temperatures are in kelvins, pressures in bars and amounts in kmol.
"""

from dataclasses import dataclass

import pandas as pd

GAS_CONSTANT = 8.314  # kJ per kmol and kelvin


@dataclass(frozen=True)
class Data:
    components: pd.DataFrame  # properties, one row for each component
    trays: int  # without the reboiler and the condenser
    feed: float
    feed_temperature: float  # where the feed starts to boil
    pressure: pd.Series  # in the reboiler, on the lowest and highest tray, and on top
    guess: pd.Series  # of the temperatures at the same places
    least_purity: float  # part of the light component in the top product
    reflux: tuple[float, float]  # least and most reflux ratio
    top_product: tuple[float, float]  # least and most amount
    bottom_product: tuple[float, float]  # least and most amount
    reflux_cost: float  # amount of top product that a reflux ratio of 1 is worth


def load() -> Data:
    places = ["reboiler", "lowest", "highest", "condenser"]
    return Data(
        components=pd.DataFrame(
            {
                "feed_share": [0.70, 0.30],
                # Critical temperature and pressure
                "critical_temperature": [562.2, 591.8],
                "critical_pressure": [48.9, 41.0],
                # Constants of the Wagner equation for the vapor pressure
                "wagner_a": [-6.98273, -7.28607],
                "wagner_b": [1.33213, 1.38091],
                "wagner_c": [-2.62863, -2.83433],
                "wagner_d": [-3.33399, -2.79168],
                # Heat capacity of the vapor as a polynomial of the temperature
                "heat_0": [-33.92, -24.35],
                "heat_1": [0.4739, 0.5125],
                "heat_2": [-3.017e-4, -2.765e-4],
                "heat_3": [7.130e-8, 4.911e-8],
            },
            index=["benzene", "toluene"],
        ),
        trays=7,
        feed=100,
        feed_temperature=363.368,
        pressure=pd.Series([1.2, 1.12, 1.08, 1.05], index=places),
        guess=pd.Series([380, 375, 360, 355], index=places),
        least_purity=0.95,
        reflux=(0.1, 0.95),
        top_product=(50, 80),
        bottom_product=(20, 50),
        reflux_cost=50,
    )
