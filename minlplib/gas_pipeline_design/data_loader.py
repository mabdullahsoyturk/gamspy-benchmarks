"""Data of a gas pipeline with two ends.

The numbers are from the model `gasnet` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    lines: dict[str, int]  # number of pipe segments in each line
    lengths: dict[str, float]  # miles from the start to the end of a branch
    widest: dict[str, float]  # largest diameter in inches
    end_pressures: dict[str, float]  # psi at the end of a branch
    start_pressure: float = 500  # psi
    start_flow: float = 600  # million cubic feet a day
    pressures: tuple[float, float] = (200, 1000)  # psi, lowest and highest
    flows: tuple[float, float] = (200, 600)  # million cubic feet a day
    segment_lengths: tuple[float, float] = (2, 200)  # miles
    thinnest: float = 4  # inches
    highest_ratio: float = 2  # of the pressures after and before a compressor
    fuel: float = 0.005  # part of the gas that a compressor uses
    pipe_factor: float = 871e-6  # of the equation for the flow in a pipe
    power_factor: float = 0.08531  # of the equation for the power of a compressor
    heat_ratio: float = 1.26  # of the gas
    compressibility: float = 0.88
    temperature: float = 520  # degrees Rankine, about 60 degrees Fahrenheit
    pipe_cost: float = 870  # dollars a year for an inch of diameter and a mile
    power_cost: float = 70 + 8  # dollars a year for a horsepower, to buy and to run
    compressor_cost: float = 10000  # dollars a year


def load() -> Data:
    """Load the only instance."""
    return Data(
        lines={"trunk": 3, "north": 4, "south": 4},
        lengths={"north": 175, "south": 200},
        widest={"trunk": 36, "north": 18, "south": 18},
        end_pressures={"north": 600, "south": 300},
    )
