"""Data of the radiation problem: the dose for each field of a grid."""

import json
from pathlib import Path

import numpy as np

from common.instances import locate

HERE = Path(__file__).parent


def load(name: str = "i6-7") -> np.ndarray:
    return np.array(json.loads(locate(HERE, name).read_text())["Intensity"])
