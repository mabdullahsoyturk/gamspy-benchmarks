"""Data of the Numberlink puzzle: the size of the grid and the pairs of numbers."""

import json
from dataclasses import dataclass
from pathlib import Path

from common.instances import locate

HERE = Path(__file__).parent
Cell = tuple[int, int]


@dataclass
class Data:
    columns: int
    rows: int
    pairs: list[tuple[Cell, Cell]]  # column and row of both cells, starting from 1


def load(name: str = "small") -> Data:
    # The small puzzle is written for this example. The others are downloaded.
    path = HERE / "data" / "small.json" if name == "small" else locate(HERE, name)
    raw = json.loads(path.read_text())
    starts, ends = (
        zip(raw[f"end_points_{end}_x"], raw[f"end_points_{end}_y"], strict=True)
        for end in ("start", "end")
    )
    return Data(
        columns=raw["X"], rows=raw["Y"], pairs=list(zip(starts, ends, strict=True))
    )
