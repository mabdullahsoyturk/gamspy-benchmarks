"""Data of the protein design problem: energies of the choices for each position."""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    energy: pd.Series  # for each position and its choice
    pair_energy: pd.Series  # for each two positions and their choices


def load(name: str = "1PGB.11p.9aa.usingEref_self") -> Data:
    raw = json.loads(locate(HERE, name).read_text())
    single = pd.DataFrame(
        {
            "i": repeat(raw["func1x"], raw["num_tuples1"]),
            "a": raw["costs1"][1::2],
            "energy": raw["costs1"][::2],
        }
    )
    pair = pd.DataFrame(
        {
            "i": repeat(raw["func2x"], raw["num_tuples2"]),
            "a": raw["costs2"][1::3],
            "j": repeat(raw["func2y"], raw["num_tuples2"]),
            "b": raw["costs2"][2::3],
            "energy": raw["costs2"][::3],
        }
    )
    # The energy "top" is for choices that aren't possible.
    single = single[single["energy"] < raw["top"]]
    pair = pair[pair["energy"] < raw["top"]]
    return Data(
        single.set_index(["i", "a"])["energy"],
        pair.set_index(["i", "a", "j", "b"])["energy"],
    )


def repeat(positions: list[int], times: list[int]) -> list[int]:
    return pd.Series(positions).repeat(times).tolist()
