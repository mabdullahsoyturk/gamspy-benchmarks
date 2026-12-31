"""Data of bin packing with contiguity: a strip and items with a width and a height."""

from dataclasses import dataclass
from pathlib import Path

from common.instances import locate

HERE = Path(__file__).parent


@dataclass
class Data:
    width: int
    items: list[tuple[int, int]]  # width and height


def load(name: str = "cl_01_020_01") -> Data:
    lines = locate(HERE, name).read_text().splitlines()
    rows = [[int(number) for number in line.split()] for line in lines]
    # The columns are the item, its width, its height, the number of copies, and more.
    (_,), (width, _), *items = [row for row in rows if row]
    return Data(width, [(row[1], row[2]) for row in items for _ in range(row[3])])
