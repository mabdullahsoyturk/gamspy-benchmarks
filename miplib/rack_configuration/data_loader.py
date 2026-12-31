"""Data of the rack configuration: how many objects of each class are allowed."""

import json
from dataclasses import dataclass
from pathlib import Path

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    most_objects: int
    limits: dict[str, tuple[int, int]]  # smallest and largest number for each class


def load(name: str = "030_e6_cc") -> Data:
    raw = json.loads(locate(HERE, name).read_text())
    classes = [
        key.removeprefix("CLASS_").removesuffix("_MIN")
        for key in raw
        if key.endswith("_MIN")
    ]
    limits = {
        name: (raw[f"CLASS_{name}_MIN"], raw[f"CLASS_{name}_MAX"]) for name in classes
    }
    return Data(raw["MAXNROFOBJECTS"], limits)
