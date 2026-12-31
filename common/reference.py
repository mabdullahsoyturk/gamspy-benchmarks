"""Reference values that a model's objective is checked against."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Published:
    """A value taken from the library or a cited paper."""

    value: float
    source: str
    integer: bool = False

    def matches(self, objective: float) -> bool:
        return _equal(objective, self.value, self.integer)


@dataclass(frozen=True)
class Proven:
    """A value from our own solve, with optimality proven by the solver."""

    value: float
    source: str
    integer: bool = False

    def matches(self, objective: float) -> bool:
        return _equal(objective, self.value, self.integer)


@dataclass(frozen=True)
class Bounded:
    """A range derived from known mathematical bounds."""

    lower: float
    upper: float
    source: str

    def matches(self, objective: float) -> bool:
        return (
            self.lower <= objective <= self.upper
            or _equal(objective, self.lower)
            or _equal(objective, self.upper)
        )


def _equal(objective: float, value: float, integer: bool = False) -> bool:
    """Compare exactly for integer objectives, otherwise within a relative 1e-4.

    Solvers return integer objectives as floats, so "exactly" allows for rounding
    noise that is far too small to hide a difference of one.
    """
    if integer:
        return round(objective) == value and abs(objective - value) < 1e-3
    return math.isclose(objective, value, rel_tol=1e-4, abs_tol=1e-9)
