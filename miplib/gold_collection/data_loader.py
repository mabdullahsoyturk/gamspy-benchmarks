"""Data of the gold problem: the houses, their gold, and the fuel between them."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    start: int  # number of the first house
    end: int
    tank: int  # largest amount of fuel
    fuel: np.ndarray  # from the house in the row to the one in the column
    gold: list[int]


def load(name: str = "mario_n_medium_4") -> Data:
    raw = json.loads(locate(HERE, name).read_text())
    return Data(
        start=raw["MarioHouse"],
        end=raw["LuigiHouse"],
        tank=raw["fuelMax"],
        fuel=np.array(raw["conso"]),
        gold=raw["goldInHouse"],
    )
