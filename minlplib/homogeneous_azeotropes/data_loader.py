"""Data of the azeotrope problem.

The numbers are from the test problem `ex14.2.1` of the handbook of Floudas et al. The
instance `ex14_2_1` of MINLPLib is the same problem.
"""

from dataclasses import dataclass, replace

import pandas as pd

COMPONENTS = ["acetone", "methyl acetate", "methanol"]


@dataclass(frozen=True)
class Data:
    # Vapor pressure of the pure component in mmHg at t degrees Celsius:
    # 10 ** (a - b / (t + c))
    antoine: pd.DataFrame
    wilson: pd.DataFrame  # interaction of two components in the liquid
    pressure: float = 760  # mmHg, which is one atmosphere
    lowest: float = 20  # temperature in degrees Celsius
    highest: float = 80
    least_share: float = 1e-6  # of a component, which keeps logarithms finite

    def select(self, components: list[str]) -> Data:
        """Keep only these components."""
        return replace(
            self,
            antoine=self.antoine.loc[components],
            wilson=self.wilson.loc[components, components],
        )


def load() -> Data:
    """Load the only instance."""
    return Data(
        antoine=pd.DataFrame(
            [
                [7.11714, 1210.595, 229.664],
                [7.06524, 1157.630, 219.726],
                [8.08097, 1582.271, 239.726],
            ],
            COMPONENTS,
            ["a", "b", "c"],
        ),
        wilson=pd.DataFrame(
            [[1, 0.480, 0.768], [1.550, 1, 0.544], [0.566, 0.650, 1]],
            COMPONENTS,
            COMPONENTS,
        ),
    )
