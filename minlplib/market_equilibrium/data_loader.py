"""Data of the market equilibrium problem.

The numbers are from the model `prolog` in the GAMS Model Library. There is only one
instance.
"""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    prices: pd.Series  # of each good before the change
    consumption: pd.DataFrame  # of each good and household before the change
    income_elasticity: pd.DataFrame  # percent more demand for one percent more income
    money_flexibility: float
    inputs: pd.DataFrame  # goods (rows) that one unit of a good (columns) needs
    resource_needs: pd.DataFrame  # one row for each good and technology
    endowment: pd.Series  # amount of each resource
    ownership: pd.DataFrame  # part of each resource (columns) that a household owns


def load() -> Data:
    """Load the only instance."""
    goods = ["food", "heavy-industry", "light-industry"]
    households = ["workers", "entrepreneurs"]
    needs = [
        ("food", 1, 1.0, 2.0),
        ("food", 2, 1.2, 1.8),
        ("food", 3, 0.8, 2.2),
        ("heavy-industry", 1, 2.0, 3.0),
        ("heavy-industry", 2, 1.8, 3.5),
        ("heavy-industry", 3, 2.4, 2.3),
        ("light-industry", 1, 3.0, 3.0),
        ("light-industry", 2, 2.7, 3.2),
        ("light-industry", 3, 3.2, 2.7),
    ]
    return Data(
        prices=pd.Series([0.5942, 1.6167, 1.31077], index=goods),
        consumption=pd.DataFrame(
            [[352, 430], [0, 0], [222, 292]], index=goods, columns=households
        ),
        income_elasticity=pd.DataFrame(
            [[0.8, 0.6], [0, 0], [1.14, 1.26]], index=goods, columns=households
        ),
        money_flexibility=-2,
        inputs=pd.DataFrame(
            [[0.06, 0, 0.244], [0.064, 0.42, 0.172], [0.048, 0.247, 0.084]],
            index=goods,
            columns=goods,
        ),
        resource_needs=pd.DataFrame(
            needs, columns=["good", "technology", "labor", "capital"]
        ).set_index(["good", "technology"]),
        endowment=pd.Series({"labor": 3712, "capital": 5000}),
        ownership=pd.DataFrame(
            {"labor": [0.9, 0.1], "capital": [0.1, 0.9]}, index=households
        ),
    )
