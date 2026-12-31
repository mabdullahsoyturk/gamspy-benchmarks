"""Data of the road strengthening problem: the main roads of Istanbul."""

from dataclasses import dataclass

import pandas as pd

# Two nodes, length, cost for strengthening, and probability to survive an earthquake.
# Links 1, 2, 15, 19 and 27 are missing, because they are on no path between the pairs
# of districts.
LINKS = {
    3: ("4", "3", 8.00, 320, 0.8),
    4: ("3", "5", 2.56, 260, 0.7),
    5: ("4", "6", 4.57, 160, 0.8),
    6: ("5", "8", 3.44, 420, 0.6),
    7: ("5", "10", 4.19, 160, 0.8),
    8: ("6", "7", 5.60, 620, 0.6),
    9: ("7", "10", 3.71, 120, 0.8),
    10: ("7", "11", 4.44, 340, 0.7),
    11: ("8", "9", 7.11, 940, 0.55),
    12: ("8", "10", 4.03, 160, 0.8),
    13: ("9", "11", 5.02, 620, 0.6),
    14: ("9", "12", 4.55, 1180, 0.5),
    16: ("11", "13", 4.26, 940, 0.55),
    17: ("12", "13", 3.64, 300, 0.7),
    18: ("12", "16", 4.19, 520, 0.6),
    20: ("13", "14", 2.45, 800, 0.55),
    21: ("14", "15", 1.80, 40, 0.8),
    22: ("15", "18", 1.97, 160, 0.7),
    23: ("16", "17", 1.61, 40, 0.8),
    24: ("17", "21", 8.09, 620, 0.6),
    25: ("18", "20", 2.87, 260, 0.7),
    26: ("18", "21", 6.35, 780, 0.6),
    28: ("20", "22", 3.91, 120, 0.8),
    29: ("21", "23", 4.11, 220, 0.7),
    30: ("23", "22", 2.27, 500, 0.6),
}
PAIRS = {
    "14-20": ("14", "20"),
    "14-7": ("14", "7"),
    "12-18": ("12", "18"),
    "9-7": ("9", "7"),
    "4-8": ("4", "8"),
}


@dataclass
class Data:
    links: pd.DataFrame  # columns from, to, length, cost and survival
    pairs: dict[str, tuple[str, str]]  # two districts for each pair
    budget: float
    penalty: float  # travel cost if there is no way between the two districts


def load(name: str = "all") -> Data:
    """Return the data for one pair of districts, such as ``9-7``, or for ``all``."""
    links = pd.DataFrame.from_dict(
        LINKS, orient="index", columns=["from", "to", "length", "cost", "survival"]
    )
    pairs = PAIRS if name == "all" else {name: PAIRS[name]}
    return Data(links, pairs, budget=1164, penalty=120)
