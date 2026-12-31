"""Data of the inscribed square problem.

An instance only has a closed curve. It is written as two functions of an angle from -pi
to pi. `math` is NumPy or `gamspy.math`, so the same formulas give points and equations.
"""

from collections.abc import Callable
from typing import Any

type Curve = Callable[[Any, Any], tuple[Any, Any]]

CURVES: dict[str, Curve] = {
    "inscribedsquare01": lambda t, math: (
        math.sin(t) * math.cos(t),
        math.sin(t) * t,
    ),
    "inscribedsquare02": lambda t, math: (
        math.sin(t) * math.cos(t - t * t),
        math.sin(t) * t,
    ),
    "inscribedsquare03": lambda t, math: (
        math.cos(t - t * t) * math.sin(t) - t * t * math.sin(2 * t + 3 * math.abs(t)),
        math.sin(t) * t + 0.5 * t * t * math.cos(t),
    ),
}


def load(name: str = "inscribedsquare01") -> Curve:
    return CURVES[name]
