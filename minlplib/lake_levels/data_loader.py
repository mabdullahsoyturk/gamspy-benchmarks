"""Data of the lake levels problem.

The numbers are from the problem `LAKES` in the CUTEst collection. There is only one
instance. The source doesn't say which units it uses.
"""

from dataclasses import dataclass

import pandas as pd

LAKES = [f"lake-{number}" for number in range(1, 6)]
PERIODS = [f"period-{number}" for number in range(1, 7)]


@dataclass(frozen=True)
class Data:
    storage_target: pd.DataFrame  # one row for each period, one column for each lake
    outflow_target: pd.DataFrame
    inflow: pd.DataFrame  # change of the water from outside
    area: pd.Series  # storage for a level of 1, for the lakes with a free outflow


def load(corrected: bool = False) -> Data:
    """Load the instance. The source has a wrong target that can be corrected."""

    def table(rows: list[list[float]]) -> pd.DataFrame:
        return pd.DataFrame(rows, index=PERIODS, columns=LAKES)

    outflow_target = table(
        [
            [232.252, 174.665, 180.539, 211.558, 232.252],
            [83.789, 173.255, 179.917, 210.585, 215.254],
            [82.916, 173.721, 182.676, 207.838, 203.855],
            [80.134, 178.654, 185.917, 206.416, 186.308],
            [65.345, 188.01, 192.568, 204.3, 201.1],
            [72.005, 193.833, 196.651, 204.25, 241.079],
        ]
    )
    if corrected:
        outflow_target.loc["period-1", "lake-1"] = 83.728
    return Data(
        storage_target=table(
            [
                [202761.072, 277791.816, 2636.996, 59987.0235, 19490.4],
                [202703.646, 277849.512, 2638.1, 59998.59, 19555.2],
                [202720.536, 277955.288, 2639.894, 60046.959, 19597.6],
                [202808.364, 278104.336, 2640.906, 60074.298, 19652.8],
                [202916.46, 278224.536, 2641.458, 60091.122, 19708.8],
                [202953.618, 278277.424, 2641.458, 60082.71, 19706.4],
            ]
        ),
        outflow_target=outflow_target,
        inflow=table(
            [
                [-22, -1, 3, -27.2, 51.5],
                [44, 162, 8, 12.5, 53.5],
                [-11, 60, 10, 18, 39],
                [124, 246, 6, 9.7, 17.2],
                [127, 175, 3, 10, 30.2],
                [78, 156, 3, 14, 23.2],
            ]
        ),
        area=pd.Series({"lake-2": 480.8, "lake-3": 4.6, "lake-4": 105.15}),
    )
