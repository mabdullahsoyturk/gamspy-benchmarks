"""Data of the toll booth problem: a road network and the best traffic for it."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    highest_toll: float
    delay: pd.Series  # travel time on each road
    flow: pd.Series  # traffic for each group of drivers and road
    tolerance: pd.Series  # extra cost that the drivers of the group accept on the road


def load(name: str = "siouxfalls") -> Data:
    lines = locate(HERE, name).read_text().splitlines()
    rows = [line.split("#")[0].replace(",", " ").split() for line in lines]
    (_, roads, _, highest_toll), *rows = [row for row in rows if row]
    network = pd.DataFrame(
        rows[: int(roads)], columns=["road", "from", "to", "flow", "delay"]
    )
    traffic = pd.DataFrame(
        rows[int(roads) :], columns=["group", "from", "to", "flow", "tolerance"]
    )
    network = network.set_index(["from", "to"])
    traffic = traffic.set_index(["group", "from", "to"]).astype(float)
    return Data(
        highest_toll=float(highest_toll),
        delay=network["delay"].astype(float),
        flow=traffic["flow"],
        tolerance=traffic["tolerance"],
    )
