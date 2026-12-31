"""Data of the process water network problem.

The numbers are from the files `Ex 1a_ WaterNetwokProblem-B-Eps.gms` and
`Ex_2__WaterNetwokProblem-B-Eps.gms` of E. Ahmetovic and I. E. Grossmann on minlp.org.
"""

from dataclasses import dataclass

import pandas as pd

NAMES = ("waternd1", "waternd2")


@dataclass(frozen=True)
class Data:
    water: pd.Series  # t/h that each process needs
    dirt: pd.DataFrame  # kg/h of each contaminant (column) that a process (row) adds
    limit: pd.DataFrame  # ppm of each contaminant that may enter a process
    units: pd.DataFrame  # investment and operating cost of each treatment unit
    removal: pd.DataFrame  # share of each contaminant that a unit removes
    river_limit: float = 10  # ppm of each contaminant that may leave the plant
    water_price: float = 1  # $/t
    hours: float = 8000  # in a year
    yearly_share: float = 0.1  # of the investment that counts for one year
    pipe_fixed: float = 6  # $ for each pipe
    pipe_factor: float = 100  # $ for a flow of 1 t/h
    pipe_exponent: float = 0.6
    pumping: float = 0.006  # $/t
    unit_exponent: float = 0.7
    smallest: float = 0.001  # added to flows, because the powers have no slope at 0


def load(name: str = "waternd1") -> Data:
    if name not in NAMES:
        raise ValueError(f"Unknown instance: {name}")
    if name == "waternd1":
        processes, contaminants = ["P1", "P2"], ["A", "B"]
        dirt = [[1, 1.5], [1, 1]]
        limit = [0, 50]
        units = {"T1": [16800, 1], "T2": [12600, 0.0067]}
        removal = [[0.95, 0], [0, 0.95]]
    else:
        processes, contaminants = ["P1", "P2", "P3", "P4", "P5"], ["A", "B", "C"]
        dirt = [[1, 1.5, 1], [1, 1, 1], [1, 1, 1], [2, 2, 2], [1, 1, 0]]
        limit = [0, 50, 50, 50, 25]
        units = {"T1": [16800, 1], "T2": [9500, 0.04], "T3": [12600, 0.0067]}
        removal = [[0.95, 0, 0], [0, 0, 0.95], [0, 0.95, 0]]
    return Data(
        water=pd.Series([40, 50, 60, 70, 80][: len(processes)], processes),
        dirt=pd.DataFrame(dirt, processes, contaminants),
        limit=pd.DataFrame({j: limit for j in contaminants}, processes),
        units=pd.DataFrame.from_dict(
            units, orient="index", columns=["investment", "operating"]
        ),
        removal=pd.DataFrame(removal, list(units), contaminants),
    )
