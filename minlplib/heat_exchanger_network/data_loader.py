"""Data of a heat exchanger network.

The numbers are from the model `synheat` in the GAMS Model Library. There is only one
instance. Costs are for a year. The source gives no units, so the kelvins are assumed.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    hot: pd.DataFrame  # streams that have to be cooled
    cold: pd.DataFrame  # streams that have to be heated
    steam: pd.Series  # heats the cold streams at the end
    water: pd.Series  # cools the hot streams at the end
    stages: int  # in each of which every hot stream can meet every cold stream
    least_difference: float  # of the temperatures in an exchanger
    unit_cost: float  # of an exchanger, heater or cooler
    area_cost: float


def load() -> Data:
    # Capacity is the heat that changes the temperature of the stream by one kelvin, and
    # transfer says how well heat passes between the stream and the wall.
    columns = ["supply", "target", "capacity", "transfer"]
    utility = ["supply", "target", "transfer", "cost"]
    return Data(
        hot=pd.DataFrame(
            [[650, 370, 10, 1], [590, 370, 20, 1]],
            index=["hot-1", "hot-2"],
            columns=columns,
        ),
        cold=pd.DataFrame(
            [[410, 650, 15, 1], [350, 500, 13, 1]],
            index=["cold-1", "cold-2"],
            columns=columns,
        ),
        steam=pd.Series([680, 680, 5, 80], index=utility),
        water=pd.Series([300, 320, 1, 15], index=utility),
        stages=2,
        least_difference=10,
        unit_cost=5500,
        area_cost=150,
    )
