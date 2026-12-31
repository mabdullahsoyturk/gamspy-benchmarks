"""Data of the chemical equilibrium problem.

The numbers are from the model `chem` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd

ATOMS_PER_COMPOUND = {
    "H": {"hydrogen": 1},
    "H2": {"hydrogen": 2},
    "H2O": {"hydrogen": 2, "oxygen": 1},
    "N": {"nitrogen": 1},
    "N2": {"nitrogen": 2},
    "NH": {"nitrogen": 1, "hydrogen": 1},
    "NO": {"nitrogen": 1, "oxygen": 1},
    "O": {"oxygen": 1},
    "O2": {"oxygen": 2},
    "OH": {"oxygen": 1, "hydrogen": 1},
}
# Free energy of one mole of each compound at 3,500 K, divided by the gas constant and
# the temperature
FREE_ENERGY = {
    "H": -10.021,
    "H2": -21.096,
    "H2O": -37.986,
    "N": -9.846,
    "N2": -28.653,
    "NH": -18.918,
    "NO": -28.032,
    "O": -14.640,
    "O2": -30.594,
    "OH": -26.11,
}


@dataclass(frozen=True)
class Data:
    atoms: pd.DataFrame  # atoms of each element (row) in each compound
    supply: pd.Series  # amount of each element in the mixture
    free_energy: pd.Series  # free energy of a mole of each compound
    pressure: float  # pressure on the mixture
    least_amount: float  # least amount of each compound, which keeps logarithms finite


def load() -> Data:
    """Load the only instance."""
    return Data(
        atoms=pd.DataFrame(ATOMS_PER_COMPOUND).fillna(0),
        supply=pd.Series({"hydrogen": 2, "nitrogen": 1, "oxygen": 1}),
        free_energy=pd.Series(FREE_ENERGY),
        pressure=750 * 0.07031,  # 750 psi in kilograms of force per square centimeter
        least_amount=0.001,
    )
