"""Data of the crystal structure problem.

The numbers are from the file `M1withinc.gms` of A. B. Smith and N. V. Sahinidis on
minlp.org.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
COPIES = 4  # atoms in the crystal for each atom that we place


@dataclass(frozen=True)
class Data:
    elements: pd.DataFrame  # electrons and number of atoms of each element
    amplitude: pd.Series  # measured value of each reflection
    # What an electron at a grid point (row) adds to a reflection (column)
    wave: pd.DataFrame


def load() -> Data:
    elements = pd.DataFrame(
        {"electrons": [6, 7, 8], "atoms": [53, 1, 7]}, ["C", "N", "O"]
    )
    amplitude = pd.read_csv(DATA / "amplitudes.csv", dtype={"reflection": str})
    wave = pd.read_csv(DATA / "waves.csv", dtype={"point": str}).set_index("point")
    electrons = elements["electrons"] ** 2 @ elements["atoms"]
    return Data(
        elements=elements,
        amplitude=amplitude.set_index("reflection")["amplitude"],
        wave=wave / (COPIES * electrons) ** 0.5,
    )
