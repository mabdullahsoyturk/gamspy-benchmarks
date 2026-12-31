"""Instances of the kissing number problem: only the dimension and number of balls."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    dimension: int
    balls: int


INSTANCES = {
    "knp3-12": Data(dimension=3, balls=12),
    "knp4-24": Data(dimension=4, balls=24),
    "knp5-40": Data(dimension=5, balls=40),
}


def load(name: str) -> Data:
    """Load an instance by its name on MINLPLib."""
    return INSTANCES[name]
