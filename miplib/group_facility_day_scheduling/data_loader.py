"""Data of the scheduling problem: the items, their facilities and their days."""

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    facilities: int
    days: int
    max_items: int  # per day
    items: pd.DataFrame  # columns: kind, produced, deadline
    allowed: list[tuple[str, int]]  # item, facility


def read_set(raw: dict) -> list[int]:
    """Read a set of numbers. A pair [3, 5] stands for 3, 4 and 5."""
    pairs = [entry if isinstance(entry, list) else [entry] * 2 for entry in raw["set"]]
    return [number for first, last in pairs for number in range(first, last + 1)]


def load(name: str = "n25f5d20m10k3") -> Data:
    raw = json.loads(locate(HERE, name).read_text())
    items = pd.DataFrame(
        {
            "kind": raw["kind"],
            "produced": raw["producedDay"],
            "deadline": raw["deadLineDay"],
        },
        index=raw["name"],
    )
    return Data(
        facilities=raw["F"],
        days=raw["MaxDay"],
        max_items=raw["MaxItemsPerDay"],
        items=items,
        allowed=[
            (item, facility)
            for item, numbers in zip(raw["name"], raw["facility"], strict=True)
            for facility in read_set(numbers)
        ],
    )
