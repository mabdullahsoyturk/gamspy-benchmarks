"""Collocation: solve differential equations as part of an optimization model.

Time is divided into intervals. In each one, the slope of the solution is a polynomial,
which is given by its values at a few points, the collocation points. The differential
equation must hold at these points. Integrating the slope gives the solution itself.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Grid:
    """Intervals of equal width, numbered from 0, with collocation points from 1.

    Each weight belongs to the slope at one point. The weighted sum of the slopes is the
    increase of the solution from the start of the interval.
    """

    width: float  # of each interval
    to_point: pd.DataFrame  # target, point, weight: increase up to the target point
    to_end: pd.DataFrame  # point, weight: increase up to the end of the interval
    interval_of: pd.DataFrame  # time, interval: the interval that contains a given time
    to_time: pd.DataFrame  # time, point, weight: increase up to a given time


def make_grid(
    end: float, intervals: int, points: int, times: Sequence[float] = ()
) -> Grid:
    """Divide the time from 0 to ``end``, and find the weights.

    ``points`` is the number of collocation points in each interval. ``times`` are times
    from 0 to ``end`` at which the solution is needed, such as those of measurements.
    """
    width = end / intervals
    positions = collocation_points(points)

    def weigh(position: float) -> list[tuple[int, float]]:
        weights = width * integration_weights(positions, position)
        return list(enumerate(weights, start=1))

    # The end is part of the last interval.
    interval_of = {time: min(int(time / width), intervals - 1) for time in times}
    return Grid(
        width=width,
        to_point=pd.DataFrame(
            [
                (target, *pair)
                for target, position in enumerate(positions, start=1)
                for pair in weigh(position)
            ],
            columns=["target", "point", "weight"],
        ),
        to_end=pd.DataFrame(weigh(1), columns=["point", "weight"]),
        interval_of=pd.DataFrame(interval_of.items(), columns=["time", "interval"]),
        to_time=pd.DataFrame(
            [
                (time, *pair)
                for time, interval in interval_of.items()
                for pair in weigh(time / width - interval)
            ],
            columns=["time", "point", "weight"],
        ),
    )


def collocation_points(count: int) -> np.ndarray:
    """Return the positions of the points in an interval from 0 to 1.

    They are the roots of a Legendre polynomial, which make the solution most accurate.
    """
    points, _ = np.polynomial.legendre.leggauss(count)
    return (points + 1) / 2


def integration_weights(points: np.ndarray, end: float) -> np.ndarray:
    """Return a weight for each point, to integrate a function from 0 to ``end``.

    The integral is the weighted sum of the values at the points. This is exact for the
    polynomial through these values.
    """
    powers = np.arange(len(points))
    # Find weights that are right for 1, t, t^2, ...
    return np.linalg.solve(
        points ** powers[:, None], end ** (powers + 1) / (powers + 1)
    )
