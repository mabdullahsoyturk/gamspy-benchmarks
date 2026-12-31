"""Data of the economic load dispatch problem.

The numbers are from the model `dispatch` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    demand: float  # power that the customers need, in MW
    generators: pd.DataFrame  # limits, cost and linear loss of each generator (row)
    loss: pd.DataFrame  # quadratic loss of each pair of generators
    fixed_loss: float  # loss of the network without any power, in MW


def load() -> Data:
    """Load the only instance."""
    names = ["p1", "p2", "p3"]
    return Data(
        demand=210,
        generators=pd.DataFrame(
            {
                "lower": [50, 37.5, 45],
                "upper": [200, 150, 180],
                "fixed cost": [213.1, 200.0, 240.0],
                "linear cost": [11.669, 10.333, 10.833],
                "quadratic cost": [0.00533, 0.00889, 0.00741],
                "linear loss": [-0.000766, -0.0000342, 0.000189],
            },
            index=names,
        ),
        loss=pd.DataFrame(
            [
                [0.000676, 0.0000953, -0.0000507],
                [0.0000953, 0.000521, 0.0000901],
                [-0.0000507, 0.0000901, 0.000294],
            ],
            index=names,
            columns=names,
        ),
        fixed_loss=0.040357,
    )
