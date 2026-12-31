"""Data of a plant that makes benzene from toluene.

The numbers are from the model `hda` in the GAMS Model Library. There is only one
instance. The streams have the same numbers as there.

Amounts are in kmol per minute, temperatures in 100 kelvins and pressures in
megapascals. Costs are in 1,000 dollars per year.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

FOLDER = Path(__file__).parent / "data"

MINUTES = 60 * 8500  # that the plant runs in a year
ELECTRICITY = 0.340  # cost of a kW
COOLING = 700  # cost of 1e12 kJ
OTHER_COST = 22.5

# Heat in kJ per kmol
REACTION_HEAT = 50100
EVAPORATION_HEAT = 30890

# Speed of the reaction (Arrhenius) and its influence on the conversion
SPEED = 6.3e10
ACTIVATION = 26167  # kelvins
CONVERSION_FACTOR = 0.372
# Diphenyl grows with the conversion
DIPHENYL_FACTOR = 0.0036
DIPHENYL_EXPONENT = -1.544

HEAT_RATIO = 1.3  # heat capacity at constant pressure divided by at constant volume
COMPRESSOR_FACTOR = 0.3665
COMPRESSOR_EFFICIENCY = 0.75
COLUMN_EFFICIENCY = 0.5  # of a tray
ABSORBER_EFFICIENCY = 0.333  # of a tray


@dataclass(frozen=True)
class Data:
    # Kind, inlets and outlets of each unit. The cost is a fixed part and a part for the
    # size, which has a different meaning for each kind of unit.
    units: pd.DataFrame
    streams: list[str]
    # Typical compositions, which give the heat capacity of a stream. Only streams that
    # are part of a heat balance have one.
    compositions: pd.DataFrame
    components: pd.DataFrame  # properties, one row for each component
    flashes: pd.DataFrame  # key component and limits
    least_vapor: pd.DataFrame  # part of a component that becomes gas in a flash
    most_vapor: pd.DataFrame
    columns: pd.DataFrame  # key components and limits
    temperatures: dict[str, tuple[float, float]]  # limits of some streams
    pressures: dict[str, float]  # of the feeds
    pressure_drop: dict[str, float]
    prices: dict[str, float]  # dollars per kmol, negative for the feeds
    fuel: list[str]  # gas that leaves the plant and is burned
    benzene: float  # that has to be made


def load() -> Data:
    units = pd.read_csv(FOLDER / "units.csv", index_col="unit", dtype={"inlets": str})
    units["inlets"] = units["inlets"].str.split()
    units["outlets"] = units["outlets"].astype(str).str.split()
    streams = {*units["inlets"].sum(), *units["outlets"].sum()}
    compositions = pd.read_csv(
        FOLDER / "compositions.csv", index_col="stream", dtype={"stream": str}
    )
    names = compositions.columns
    flash_names = ["main-flash", "low-flash", "toluene-flash"]
    feed = (3.0, 3.0)
    return Data(
        units=units,
        streams=sorted(streams, key=int),
        compositions=compositions,
        components=pd.DataFrame(
            {
                "heat_capacity": [30, 40, 225, 225, 450],  # kJ per kmol and kelvin
                "antoine_a": [13.6333, 15.2243, 15.9008, 16.0137, 16.6832],
                "antoine_b": [164.9, 897.84, 2788.51, 3096.52, 4602.23],
                "antoine_c": [3.19, -7.16, -52.36, -53.67, -70.42],
                # cm3 through a cm2 in a second, for a cm of mercury
                "permeability": [55e-6, 2.3e-6, 0, 0, 0],
                "hydrogen_feed": [0.95, 0.05, 0, 0, 0],  # composition
                "toluene_feed": [0, 0, 0, 1, 0],
                "reaction": [-1, 1, 1, -1, 0],  # toluene + H2 -> benzene + CH4
                "side_reaction": [1, 0, -2, 0, 1],  # 2 benzene -> diphenyl + H2
                "fuel_price": [1.08, 3.37, 0, 0, 0],  # dollars per kmol
                # Amount that enters the absorber as gas for each kmol that stays gas
                "kept": [1.0003, 1.0008, 0, 0, 1e4],
            },
            index=names,
        ),
        flashes=pd.DataFrame(
            {
                "key": ["CH4", "CH4", "toluene"],
                "coldest": [3.0, 3.0, 3.0],
                "hottest": [4.5, 4.5, 6.5],
                "least_pressure": [2.5, 0.1, 0.1],
                "most_pressure": [3.25, 3.25, 3.25],
            },
            index=flash_names,
        ),
        least_vapor=pd.DataFrame(
            [
                [0.975, 0.975, 0, 0, 0],
                [0.975, 0.975, 0, 0, 0],
                [0.99, 0.99, 0.9, 0.9, 0],
            ],
            index=flash_names,
            columns=names,
        ),
        most_vapor=pd.DataFrame(
            [[1, 1, 0.075, 0.05, 0.001], [1, 1, 0.2, 0.1, 0.01], [1, 1, 1, 1, 0.4]],
            index=flash_names,
            columns=names,
        ),
        columns=pd.DataFrame(
            {
                "light_key": ["CH4", "benzene", "toluene"],
                "heavy_key": ["benzene", "toluene", "diphenyl"],
                "least_pressure": [1.02, 0.1, 0.1],
                "most_pressure": [1.02, 0.4, 0.25],
                "least_stages": [0, 8, 0],
                "most_stages": [4, 14, 4],
                "least_reflux": [0.02, 0.5, 0.02],
                "most_reflux": [0.1, 2.0, 0.1],
            },
            index=["stabilizer-column", "benzene-column", "toluene-column"],
        ),
        temperatures={
            **{"1": feed, "66": feed, "67": feed},
            **{"9": (8.943, 10), "16": (3, 8.943), "26": (3.2, 3.2)},
            **{"49": (2, 10), "50": (2, 10), "51": (2, 10)},
        },
        pressures={"1": 3.93, "66": 3.93},
        pressure_drop={
            "furnace": 0.4826,
            "adiabatic-reactor": 0.20684,
            "isothermal-reactor": 0.20684,
        },
        prices={"1": -2.5, "66": -14, "67": -14, "31": 19.9, "35": 11.84},
        fuel=["4", "28", "53", "55"],
        benzene=2.08,
    )
