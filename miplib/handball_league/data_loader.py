"""Data of the handball league: arenas, divisions, derbies and pairs of teams."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    no_arena: np.ndarray  # one row for each team, one column for each of the 33 rounds
    divisions: list[set[int]]
    derbies: list[tuple[int, set[int]]]  # round and teams
    pairs: list[tuple[int, int]]  # teams that never play at home in the same round


def load(name: str = "handball14") -> Data:
    raw = json.loads(locate(HERE, name).read_text())
    derbies = zip(raw["derby_period"], map(read_set, raw["derby_set"]), strict=True)
    return Data(
        no_arena=np.array(raw["nohome"]),
        divisions=[read_set(raw["group1"]), read_set(raw["group2"])],
        derbies=list(derbies),
        pairs=[tuple(sorted(read_set(pair))) for pair in raw["cpairs"]],
    )


def read_set(raw: dict[str, list]) -> set[int]:
    """Read a set such as {"set": [1, [3, 5]]}, which has 1, 3, 4 and 5."""
    parts = [part if isinstance(part, list) else [part] * 2 for part in raw["set"]]
    return {number for start, end in parts for number in range(start, end + 1)}
