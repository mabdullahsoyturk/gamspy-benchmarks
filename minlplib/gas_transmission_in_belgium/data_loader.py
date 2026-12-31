"""Data of the gas network of Belgium.

The numbers are from the model `gastrans` in the GAMS Model Library. There is only one
instance. Flows are in millions of cubic meters a day.
"""

from dataclasses import dataclass

import pandas as pd

UNLIMITED = float("inf")


@dataclass(frozen=True)
class Data:
    towns: pd.DataFrame  # one row for each town
    pipes: pd.DataFrame  # one row for each pipe
    temperature: float = 281.15  # of the gas in kelvin
    roughness: float = 0.05  # of the inner side of the pipes in mm
    density: float = 0.616  # of the gas, compared with air
    compressibility: float = 0.8


def load() -> Data:
    """Load the only instance."""
    towns = pd.DataFrame(
        [
            ["Anderlues", 0, 1.2, 0, 66.2, 0],
            ["Antwerpen", -UNLIMITED, -4.034, 30, 80, 0],
            ["Arlon", -UNLIMITED, -0.222, 0, 66.2, 0],
            ["Berneau", 0, 0, 0, 66.2, 0],
            ["Blaregnies", -UNLIMITED, -15.616, 50, 66.2, 0],
            ["Brugge", -UNLIMITED, -3.918, 30, 80, 0],
            ["Dudzele", 0, 8.4, 0, 77, 2.28],
            ["Gent", -UNLIMITED, -5.256, 30, 80, 0],
            ["Liege", -UNLIMITED, -6.385, 30, 66.2, 0],
            ["Loenhout", 0, 4.8, 0, 77, 2.28],
            ["Mons", -UNLIMITED, -6.848, 0, 66.2, 0],
            ["Namur", -UNLIMITED, -2.12, 0, 66.2, 0],
            ["Petange", -UNLIMITED, -1.919, 25, 66.2, 0],
            ["Peronnes", 0, 0.96, 0, 66.2, 1.68],
            ["Sinsin", 0, 0, 0, 63, 0],
            ["Voeren", 20.344, 22.012, 50, 66.2, 1.68],
            ["Wanze", 0, 0, 0, 66.2, 0],
            ["Warnand", 0, 0, 0, 66.2, 0],
            ["Zeebrugge", 8.87, 11.594, 0, 77, 2.28],
            ["Zomergem", 0, 0, 0, 80, 0],
        ],
        columns=[
            "town",
            "least_supply",  # supply minus demand
            "most_supply",
            "least_pressure",  # in bar
            "most_pressure",
            "price",  # in dollars per million BTU
        ],
    ).set_index("town")
    pipes = pd.DataFrame(
        [
            [1, "Zeebrugge", "Dudzele", 890, 4, False],
            [2, "Zeebrugge", "Dudzele", 890, 4, False],
            [3, "Dudzele", "Brugge", 890, 6, False],
            [4, "Dudzele", "Brugge", 890, 6, False],
            [5, "Brugge", "Zomergem", 890, 26, False],
            [6, "Loenhout", "Antwerpen", 590.1, 43, False],
            [7, "Antwerpen", "Gent", 590.1, 29, False],
            [8, "Gent", "Zomergem", 590.1, 19, False],
            [9, "Zomergem", "Peronnes", 890, 55, False],
            [10, "Voeren", "Berneau", 890, 5, True],
            [11, "Voeren", "Berneau", 395, 5, True],
            [12, "Berneau", "Liege", 890, 20, False],
            [13, "Berneau", "Liege", 395, 20, False],
            [14, "Liege", "Warnand", 890, 25, False],
            [15, "Liege", "Warnand", 395, 25, False],
            [16, "Warnand", "Namur", 890, 42, False],
            [17, "Namur", "Anderlues", 890, 40, False],
            [18, "Anderlues", "Peronnes", 890, 5, False],
            [19, "Peronnes", "Mons", 890, 10, False],
            [20, "Mons", "Blaregnies", 890, 25, False],
            [21, "Warnand", "Wanze", 395.5, 10.5, False],
            [22, "Wanze", "Sinsin", 315.5, 26, True],
            [23, "Sinsin", "Arlon", 315.5, 98, False],
            [24, "Arlon", "Petange", 315.5, 6, False],
        ],
        columns=["pipe", "start", "end", "diameter", "length", "compressor"],
    ).set_index("pipe")  # diameters in mm and lengths in km
    return Data(towns, pipes)
