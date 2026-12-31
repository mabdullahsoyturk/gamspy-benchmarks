"""Data of the maximum determinant problem.

An instance only has the size of the matrix.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Data:
    size: int  # rows and columns of the matrix


def load(size: int = 5) -> Data:
    return Data(size)
