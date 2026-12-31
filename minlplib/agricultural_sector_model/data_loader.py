"""Data of the agricultural sector model.

The numbers are from the model `demo7` in the GAMS Model Library. There is only one
instance. Land is in 1,000 hectares, crops are in 1,000 tons and money is in 1,000
dollars.
"""

from dataclasses import dataclass

import pandas as pd

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun"]
MONTHS += ["jul", "aug", "sep", "oct", "nov", "dec"]
CROPS = ["wheat", "clover", "beans", "onions", "cotton", "maize", "tomato"]
NAN = float("nan")

# Part of each month in which a crop is on the field
LAND = [
    [1, 1, 1, 1, 0, 0, 0],
    [1, 1, 1, 1, 0, 0, 0],
    [1, 0.5, 1, 1, 0.5, 0, 0],
    [1, 0, 1, 1, 1, 0, 0],
    [1, 0, 0, 0.25, 1, 0.25, 0],
    [0, 0, 0, 0, 1, 1, 0],
    [0, 0, 0, 0, 1, 1, 0.75],
    [0, 0, 0, 0, 1, 1, 1],
    [0, 0, 0, 0, 1, 1, 1],
    [0, 0, 0, 0, 1, 0.5, 1],
    [0.5, 0.25, 0.25, 0.5, 0.75, 0, 0.75],
    [1, 1, 1, 1, 0, 0, 0],
]
# Days of work that a hectare of each crop needs in each month
WORK = [
    [1.72, 4.5, 0.75, 5.16, 0, 0, 0],
    [0.5, 1, 0.75, 5, 0, 0, 0],
    [1, 8, 0.75, 5, 5, 0, 0],
    [1, 0, 16, 19.58, 5, 0, 0],
    [17.16, 0, 0, 2.42, 9, 4.3, 0],
    [2.34, 0, 0, 0, 2, 5.04, 0],
    [0, 0, 0, 0, 1.5, 7.16, 17],
    [0, 0, 0, 0, 2, 7.97, 15],
    [0, 0, 0, 0, 1, 4.41, 12],
    [0, 0, 0, 0, 26, 1.12, 7],
    [2.43, 2.5, 7.5, 11.16, 12, 0, 6],
    [1.35, 7.5, 0.75, 4.68, 0, 0, 0],
]


@dataclass(frozen=True)
class Data:
    land_use: pd.DataFrame  # part of each month (row) in which a crop is on the field
    work: pd.DataFrame  # days of work per hectare in each month (row)
    crops: pd.DataFrame  # season, yield and cash cost of each crop (row)
    market: pd.DataFrame  # prices and demand of each crop (row) that is sold
    feed: pd.DataFrame  # tons of each feed (row) that an animal eats with each recipe
    straw_yield: float  # tons of straw per hectare of wheat
    farms: float  # number of farms, in thousands
    farm_size: float  # hectares per farm
    family_days: float  # days per month that the family of a farm can work
    family_wage: float  # least pay per day for which a family works, in dollars
    hired_wage: float  # pay per day of other workers, in dollars
    animal_days: float  # days of work per month for an animal
    animal_plowing: float  # hectares that an animal plows in a season
    tractor_cost: float  # cost of plowing a hectare with a tractor, in dollars


def load() -> Data:
    """Load the only instance."""
    winter = ["wheat", "clover", "beans", "onions"]
    return Data(
        land_use=pd.DataFrame(LAND, index=MONTHS, columns=CROPS),
        work=pd.DataFrame(WORK, index=MONTHS, columns=CROPS),
        crops=pd.DataFrame(
            {
                "season": ["winter" if c in winter else "summer" for c in CROPS],
                "yield": [1.5, 6, 1, 3, 1.5, 2, 3],
                "cash cost": [10, 0, 5, 50, 80, 5, 50],
            },
            index=CROPS,
        ),
        market=pd.DataFrame(
            {
                "price": [100, 200, 125, 350, 70, 120],
                "demand": [2700, 900, 700, 2100, 3800, 500],
                "elasticity": [-0.8, -0.4, -1, -1, -0.5, -1.2],
                "export price": [NAN, NAN, 40, 300, NAN, 60],
                "import price": [140, 270, NAN, NAN, 85, NAN],
            },
            index=[c for c in CROPS if c != "clover"],
        ),
        feed=pd.DataFrame(
            {"recipe 1": [1.3, 1.6], "recipe 2": [2.0, 0.8]}, index=["clover", "straw"]
        ),
        straw_yield=1.75,
        farms=1000,
        farm_size=4,
        family_days=25,
        family_wage=3,
        hired_wage=4,
        animal_days=2,
        animal_plowing=2,
        tractor_cost=40,
    )
