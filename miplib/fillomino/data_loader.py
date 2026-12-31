"""Data of the Fillomino puzzle: the numbers that are given."""

import json
from pathlib import Path

import numpy as np

from common.instances import locate

HERE = Path(__file__).parent


def load(name: str = "7x7_0") -> np.ndarray:
    """Read a puzzle. An empty cell has a 0."""
    return np.array(json.loads(locate(HERE, name).read_text())["puzzle"])
