"""Data of the batch plant design problem with uncertain demand.

The numbers are from the test problems `ex8.2.1` and `ex8.2.4` of the handbook of
Floudas et al. The instances `ex8_2_1b` and `ex8_2_4b` of MINLPLib are the same
problems.
"""

from dataclasses import dataclass
from itertools import product
from math import exp, pi

import numpy as np
import pandas as pd

PRODUCTS = ["product-1", "product-2"]
STAGES = ["stage-1", "stage-2", "stage-3"]


@dataclass(frozen=True)
class Data:
    size: pd.DataFrame  # liters of each stage (column) for a kg of each product
    time: pd.DataFrame  # hours of a batch of each product in each stage (column)
    price: pd.Series  # of a kg of each product
    demand: pd.DataFrame  # kg of each product (column) in each scenario (row)
    weight: pd.Series  # of each scenario in the expected revenue
    least_production: pd.Series  # kg of each product
    mixed: bool  # whether batches of different products can take turns
    cost_factor: float = 0.3 * 10
    cost_exponent: float = 0.6
    least_volume: float = 500  # liters
    most_volume: float = 4500  # liters
    horizon: float = 8  # hours


def load(name: str = "ex8_2_4b") -> Data:
    """Load ex8_2_1b (one product after the other) or ex8_2_4b (mixed)."""
    if name not in ("ex8_2_1b", "ex8_2_4b"):
        raise ValueError(f"Unknown instance: {name}")

    # Each demand has a normal distribution, cut off at four standard deviations.
    mean = pd.Series([200, 100], PRODUCTS)
    deviation = 10
    reach = 4 * deviation

    # Gaussian quadrature replaces the integral over the demands by a weighted sum over
    # 5 x 5 scenarios. Its points are between -1 and 1.
    points, point_weights = np.polynomial.legendre.leggauss(5)
    density = [
        exp(-((reach * point / deviation) ** 2) / 2) / (deviation * (2 * pi) ** 0.5)
        for point in points
    ]
    shares = reach * point_weights * density
    pairs = list(product(range(5), repeat=2))
    scenarios = [f"{a + 1}-{b + 1}" for a, b in pairs]
    return Data(
        size=pd.DataFrame([[2, 3, 4], [4, 6, 3]], PRODUCTS, STAGES),
        time=pd.DataFrame([[8, 20, 8], [16, 4, 4]], PRODUCTS, STAGES),
        price=pd.Series([5.5, 7], PRODUCTS),
        demand=pd.DataFrame(
            [mean + reach * points[list(pair)] for pair in pairs], scenarios
        ),
        weight=pd.Series([shares[a] * shares[b] for a, b in pairs], scenarios),
        least_production=mean - reach,
        mixed=name == "ex8_2_4b",
    )
