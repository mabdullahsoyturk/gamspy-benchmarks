"""Data of the traveling salesman problem with neighborhoods.

The numbers are from the files `tspn5.dat` to `tspn15.dat` of I. Gentilini on minlp.org.
"""

from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
NAMES = ["tspn05", "tspn08", "tspn10", "tspn12", "tspn15"]


def load(name: str = "tspn05") -> pd.DataFrame:
    """Load the center of each ellipse and its radius in both directions."""
    if name not in NAMES:
        raise ValueError(f"Unknown instance: {name}")
    return pd.read_csv(DATA / f"{name}.csv", index_col="place")
