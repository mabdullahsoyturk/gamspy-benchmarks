"""Data of the space truss design problem.

The numbers are from the file `space-25.dat` in the MacMINLP collection. `bars.csv` has
the vector from one end of a bar to the other. Lengths are in inches, areas in square
inches, forces in 1,000 pounds and weights in pounds.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
AXES = ["x", "y", "z"]


@dataclass(frozen=True)
class Data:
    bars: pd.DataFrame  # one row for each bar, with its ends and direction
    sizes: list[float]  # areas that can be bought
    force: pd.DataFrame  # that pulls at a joint, one column for each axis
    most_shift: pd.DataFrame  # how far a joint may move
    stiffness: float  # Young's modulus
    most_stress: float
    density: float


def load() -> Data:
    """Load the truss with 25 bars."""
    bars = pd.read_csv(
        DATA / "bars.csv", dtype={"group": str, "from": str, "to": str}, index_col="bar"
    ).rename(columns={"dx": "x", "dy": "y", "dz": "z"})
    joints = [str(joint) for joint in range(1, 7)]
    return Data(
        bars=bars.assign(length=(bars[AXES] ** 2).sum(axis=1) ** 0.5),
        sizes=[size / 10 for size in range(1, 27)] + [2.8, 3.0, 3.2, 3.4],
        force=pd.DataFrame(
            {"1": (1, 10, -10), "2": (0, 10, -10), "3": (0.5, 0, 0), "6": (0.6, 0, 0)},
            index=AXES,
        ).T.reindex(joints, fill_value=0),
        most_shift=pd.DataFrame(0.35, index=["1", "2"], columns=["x", "y"]),
        stiffness=1e4,
        most_stress=40,
        density=0.1,
    )
