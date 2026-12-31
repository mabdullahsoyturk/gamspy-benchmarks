"""Data of the safety layout problem.

The numbers are from the files `SLay04M.gms` to `SLay10M.gms` of the CMU-IBM project.
All instances use the first units of the same list.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    units: pd.DataFrame  # size, safe point and moving cost of each unit
    connections: pd.DataFrame  # cost for each pair of units
    area: float  # length and width of the area


def load(name: str = "slay05m") -> Data:
    """Load slay04m to slay10m. The number says how many units there are."""
    names = {f"slay{count:02}m": count for count in range(4, 11)}
    if name not in names:
        raise ValueError(f"Unknown instance: {name}")
    count = names[name]
    units = pd.read_csv(DATA / "units.csv", index_col="unit")
    connections = pd.read_csv(DATA / "connections.csv")
    return Data(
        units=units.loc[:count],
        connections=connections[connections["unit_2"] <= count],
        area=30 if count <= 6 else 40,
    )
