"""Data of pipe routing: boxes in a plant, and pipes that are added one by one."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
MOST_LEGS = 9


@dataclass
class Data:
    # Columns x, y, z, x2, y2 and z2 (two opposite corners) and gap, the distance that a
    # pipe needs
    obstacles: pd.DataFrame
    zones: pd.DataFrame  # the same corners, and the cost for a support of a bend there
    pipe: pd.Series  # one row of pipes.csv
    # Smallest and largest coordinates of all bends
    area: dict[str, tuple[int, int]]


def load(number: str = "3") -> Data:
    """Return the data for one pipe.

    The pipes with smaller numbers, and the ends of those with larger numbers, are
    obstacles.
    """
    pipe = pd.read_csv(DATA / "pipes.csv", index_col="pipe").loc[int(number)]
    boxes = pd.read_csv(DATA / "boxes.csv", index_col="box")
    boxes = boxes[(boxes["first"] <= int(number)) & (boxes["last"] >= int(number))]
    for axis, size in [("x", "width"), ("y", "depth"), ("z", "height")]:
        boxes[f"{axis}2"] = boxes[axis] + boxes[size]
    corners = ["x", "y", "z", "x2", "y2", "z2"]

    is_zone = boxes["kind"].isin(["zone", "rack level"])
    zones = boxes.loc[is_zone, corners]
    # The original divides all costs by 100 and adds 1. A bend on a level of the rack
    # needs no other support.
    zones["cost"] = (boxes["kind"] == "zone") * 50 + 1
    pipe["unit_cost"] = pipe["unit_cost"] // 100 + 1
    pipe["bend_cost"] = pipe["bend_cost"] // 100 + 1
    area = {"x": (-15, 365), "y": (5, 194), "z": (0, 215)}
    return Data(boxes.loc[~is_zone, [*corners, "gap"]], zones, pipe, area)
