"""Data of the pattern problem: the features of positive and negative examples."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    patterns: int
    positive: np.ndarray  # True if the example (row) has the feature (column)
    negative: np.ndarray


def read_examples(rows: list[dict], features: int) -> np.ndarray:
    """Read the features of each example. A pair [3, 5] stands for 3, 4 and 5."""
    result = np.zeros((len(rows), features), dtype=bool)
    for example, row in zip(result, rows, strict=True):
        for entry in row["set"]:
            first, last = entry if isinstance(entry, list) else (entry, entry)
            example[first - 1 : last] = True
    return result


def load(name: str = "hepatitis-k2", patterns: int = 1) -> Data:
    """Read an instance for the given number of patterns.

    The number in the file is not used, so one file works for any number.
    """
    raw = json.loads(locate(HERE, name).read_text())
    return Data(
        patterns=patterns,
        positive=read_examples(raw["TDB_pos"], raw["NrI"]),
        negative=read_examples(raw["TDB_neg"], raw["NrI"]),
    )
