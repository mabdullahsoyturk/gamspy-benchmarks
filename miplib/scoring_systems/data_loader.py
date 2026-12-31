"""Data of the scoring problem: the features and the class of each example."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    features: pd.DataFrame  # one row for each example, whole numbers
    label: pd.Series  # 1 or -1
    price: float  # price of a feature, in errors
    max_features: int
    max_points: int = 10
    max_start: int = 100

    @property
    def point_price(self) -> float:
        """Price of a point. All points together cost less than one feature."""
        most = self.max_points * self.features.shape[1] + self.max_start
        return self.price / (2 * most)


def load(name: str = "breastcancer-regularized") -> Data:
    """Read an instance. The part after the dash is the kind of problem."""
    file, kind = name.split("-", 1)
    table = pd.read_csv(locate(HERE, f"{file}_processed"))
    table.index = [f"e{number}" for number in range(1, len(table) + 1)]
    # The first column is the class, 0 or 1.
    features = table.iloc[:, 1:]
    count = features.shape[1]
    # All features together cost less than one error, except in "regularized".
    small = 0.9 / (count + 1)
    return Data(
        features=features,
        label=2 * table.iloc[:, 0] - 1,
        price=0.01 * len(table) if kind == "regularized" else small,
        max_features=5 if kind == "max_5_features" else count,
    )
