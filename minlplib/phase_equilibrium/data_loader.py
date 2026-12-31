"""Data of the phase equilibrium problem.

The numbers are from the test problems `ex6.1.1` and `ex6.1.3` of the handbook of
Floudas et al. The instances `ex6_1_1` and `ex6_1_3` of MINLPLib are the same problems.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Data:
    amount: pd.Series  # moles of each component in the mixture
    tau: pd.DataFrame  # interaction of two components, not symmetric
    alpha: pd.DataFrame  # interaction of two components, symmetric
    least_amount: float = 1e-7  # moles in a phase, which keeps logarithms finite

    @property
    def interaction(self) -> pd.DataFrame:
        return np.exp(-self.alpha * self.tau)


def load(name: str = "ex6_1_3") -> Data:
    """Load ex6_1_1 (two components) or ex6_1_3 (three components)."""
    if name == "ex6_1_1":
        components = ["butyl acetate", "water"]
        amount = [0.5, 0.5]
        tau = [[0, 3.00498], [4.69071, 0]]
        alpha = [[0, 0.391965], [0.391965, 0]]
    elif name == "ex6_1_3":
        components = ["toluene", "water", "aniline"]
        amount = [0.2995, 0.1998, 0.4994]
        tau = [[0, 4.93035, 1.59806], [7.77063, 0, 4.18462], [0.03509, 1.27932, 0]]
        alpha = [[0, 0.2485, 0.3], [0.2485, 0, 0.3412], [0.3, 0.3412, 0]]
    else:
        raise ValueError(f"Unknown instance: {name}")
    return Data(
        amount=pd.Series(amount, components),
        tau=pd.DataFrame(tau, components, components),
        alpha=pd.DataFrame(alpha, components, components),
    )
