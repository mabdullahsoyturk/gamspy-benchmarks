"""Data of the hydro scheduling problem.

The numbers are from the file `MINLP_EX3.gms` of P. M. Castro on minlp.org.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
PLANTS = {"hydroenergy1": 2, "hydroenergy2": 4, "hydroenergy3": 7}


@dataclass(frozen=True)
class Data:
    plants: pd.DataFrame  # limits and power of each plant, and where its water flows to
    prices: pd.Series  # of electricity in each hour
    inflows: pd.DataFrame  # million m3 into each reservoir (column) in each hour
    start_cost: float = 2.5  # for each MW of the largest power
    ramp: float = 0.5  # largest change of the flow in an hour, as a share of the most


def load(name: str = "hydroenergy1") -> Data:
    """Load the first plants of the river. How many depends on the instance."""
    if name not in PLANTS:
        raise ValueError(f"Unknown instance: {name}")
    plants = pd.read_csv(DATA / "plants.csv", dtype={"flows_to": str})
    plants = plants.astype({"plant": str}).set_index("plant").iloc[: PLANTS[name]]
    # The flows are in m3 in a second. The model needs million m3 in an hour.
    plants[["min_flow", "max_flow"]] *= 3600 / 1e6
    inflows = pd.read_csv(DATA / "inflows.csv", index_col="hour")
    return Data(
        plants=plants,
        prices=pd.read_csv(DATA / "prices.csv", index_col="hour")["price"],
        inflows=inflows[inflows.columns.intersection(plants.index)],
    )
