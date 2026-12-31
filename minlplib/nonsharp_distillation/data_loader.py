"""Data of the nonsharp distillation problem.

The numbers are from the model `nsharpx` in the GAMS Model Library, which has the
products of the instance `nous2`. The instance `nous1` only differs in the products.
They are the right-hand sides of the equations `e23` to `e28` in its file on MINLPLib.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    feed: pd.Series  # amount of each component
    products: pd.DataFrame  # amounts, one row for each component
    columns: pd.DataFrame  # one row for each column
    least_recovery: float  # of a key component


PRODUCTS = {
    "nous1": {"product-1": [30, 50, 30], "product-2": [70, 50, 70]},
    "nous2": {"product-1": [80, 30, 20], "product-2": [20, 70, 80]},
}


def load(name: str = "nous2") -> Data:
    """Load an instance by its name."""
    components = ["A", "B", "C"]
    return Data(
        feed=pd.Series(100, index=components),
        products=pd.DataFrame(PRODUCTS[name], index=components),
        # Column 1 separates A from B, and column 2 separates B from C. The cost of a
        # column is a fixed part and a part that is proportional to its feed. The other
        # numbers say how that part depends on the recoveries and on the content of the
        # feed.
        columns=pd.DataFrame(
            {
                "light_key": ["A", "B"],
                "heavy_key": ["B", "C"],
                "fixed_cost": [0.23947, 0.75835],
                "flow_cost": [-0.0139904, -0.0661588],
                "light_recovery_cost": [0.0093514, 0.0338147],
                "heavy_recovery_cost": [0.0077308, 0.0373349],
                "cost_A": [-0.0005719, 0.0016371],
                "cost_B": [0.0042656, 0.0288996],
                "cost_C": [0.0, 0.0],
            },
            index=["column-1", "column-2"],
        ),
        least_recovery=0.85,
    )
