"""Boards of peg solitaire.

A file shows the board at the start. A `*` is a hole with a peg, a `-` is an empty
hole, and a `+` is an empty hole that must have the last peg. The rows have the letters
a, b, c and so on, and the columns the numbers from 1.
"""

from dataclasses import dataclass
from pathlib import Path
from string import ascii_lowercase

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    pegs: dict[str, int]  # 1 for a hole with a peg at the start, otherwise 0
    last: str | None  # hole for the last peg, or None if it can be in any hole
    jumps: pd.DataFrame  # columns start, over, end


def load(name: str = "small") -> Data:
    pegs, places, last = {}, {}, None
    for row, line in enumerate((DATA / f"{name}.txt").read_text().splitlines()):
        for column, character in enumerate(line):
            if character in "*-+":
                hole = f"{ascii_lowercase[row]}{column + 1}"
                places[row, column] = hole
                pegs[hole] = int(character == "*")
                if character == "+":
                    last = hole
    jumps = [
        (start, places[row + down, column + right], places[end])
        for (row, column), start in places.items()
        for down, right in ((0, 1), (1, 0), (0, -1), (-1, 0))
        if (end := (row + 2 * down, column + 2 * right)) in places
        # The board can't have a gap between these two holes.
        and (row + down, column + right) in places
    ]
    return Data(
        pegs=pegs,
        last=last,
        jumps=pd.DataFrame(
            jumps,
            index=[f"{start}-{end}" for start, _, end in jumps],
            columns=["start", "over", "end"],
        ),
    )
