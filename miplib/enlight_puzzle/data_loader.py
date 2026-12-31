"""Data of the EnLight puzzle: which lamps are on at the start."""

from pathlib import Path

import numpy as np

DATA = Path(__file__).parent / "data"


def load(name: str = "enlight8") -> np.ndarray:
    """Return the board, with 1 for a lamp that is on and 0 for the others.

    The file of `enlight_hard` has one line for each row, with `*` for a lamp that is
    on. In all other instances, such as `enlight8`, the number is the size of the board,
    and only the lamp in the first corner is on.
    """
    path = DATA / f"{name}.txt"
    if path.exists():
        return np.array(
            [[lamp == "*" for lamp in line] for line in path.read_text().split()],
            dtype=int,
        )
    size = int(name.removeprefix("enlight"))
    board = np.zeros((size, size), dtype=int)
    board[0, 0] = 1
    return board
