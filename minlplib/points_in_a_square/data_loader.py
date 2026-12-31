"""Instances of points in a square: only the number of points."""

INSTANCES = {
    "pointpack02": 2,
    "pointpack04": 4,
    "pointpack06": 6,
    "pointpack08": 8,
    "pointpack10": 10,
    "pointpack12": 12,
    "maxmin": 13,
    "pointpack14": 14,
}


def load(name: str) -> int:
    """Load the number of points of an instance on MINLPLib."""
    return INSTANCES[name]
