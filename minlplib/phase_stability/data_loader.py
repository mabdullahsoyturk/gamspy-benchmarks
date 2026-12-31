"""Data of the phase stability problem.

The numbers are from the test problems `ex6.1.2` and `ex6.1.4` of the handbook of
Floudas et al. The instances `ex6_1_2` and `ex6_1_4` of MINLPLib are the same problems.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Data:
    share: pd.Series  # mole fraction of each component in the mixture
    potential: pd.Series  # chemical potential of each component in the mixture
    tau: pd.DataFrame  # interaction of two components, not symmetric
    alpha: pd.DataFrame  # interaction of two components, symmetric
    least_share: float = 1e-6  # in the new phase, which keeps logarithms finite

    @property
    def interaction(self) -> pd.DataFrame:
        return np.exp(-self.alpha * self.tau)


def load(name: str = "ex6_1_4") -> Data:
    """Load ex6_1_2 (two components) or ex6_1_4 (three components)."""
    if name == "ex6_1_2":
        components = ["butyl acetate", "water"]
        share = [0.5, 0.5]
        potential = [-0.06391, 0.02875]
        tau = [[0, 3.00498], [4.69071, 0]]
        alpha = [[0, 0.391965], [0.391965, 0]]
    elif name == "ex6_1_4":
        components = ["toluene", "water", "aniline"]
        share = [0.29989, 0.20006, 0.50005]
        potential = [-0.28809, 0.29158, -0.59336]
        tau = [[0, 4.93035, 1.59806], [7.77063, 0, 4.18462], [0.03509, 1.27932, 0]]
        alpha = [[0, 0.2485, 0.3], [0.2485, 0, 0.3412], [0.3, 0.3412, 0]]
    else:
        raise ValueError(f"Unknown instance: {name}")
    return Data(
        share=pd.Series(share, components),
        potential=pd.Series(potential, components),
        tau=pd.DataFrame(tau, components, components),
        alpha=pd.DataFrame(alpha, components, components),
    )
