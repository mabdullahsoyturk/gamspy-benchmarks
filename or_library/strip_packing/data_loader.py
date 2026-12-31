"""Read the OR-Library strip packing file into DataFrames.

The file contains several problems in seven categories. A name such as strip1-C1P2
stands for the second problem in category 1.
"""

import math
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    strip_width: int
    lowest_height: int  # the total area of the items needs at least this height
    max_height: int  # a height that is certainly enough
    items: pd.DataFrame  # item, count: items of the same size are counted together
    shapes: pd.DataFrame  # shape, item, width, height: each way to turn an item


def load(name: str) -> Data:
    """Load a problem by name, such as strip1-C1P1."""
    file, _, problem = name.partition("-")
    problems = load_file(file)
    if problem not in problems:
        raise ValueError(f"Use {file}- and one of these: {', '.join(problems)}")
    return problems[problem]


def load_file(file: str) -> dict[str, Data]:
    """Load all problems in a file, such as strip1."""
    # The introduction of the file has characters that aren't UTF-8.
    text = instances.locate(HERE, file).read_text(encoding="latin-1")
    problems = {}
    for number, category in enumerate(re.split(r"Category \d+:", text)[1:], start=1):
        # For example: "25 items, object: 40 x 15"
        strip_width = int(re.search(r"object:\s*(\d+)\s*x", category)[1])
        for index, problem in enumerate(
            re.split(r"Problem \d+:", category)[1:], start=1
        ):
            count = int(re.search(r"Number of rectangles:\s*(\d+)", problem)[1])
            # Each row has the height of an item, a tab and its width.
            sizes = [
                (int(width), int(height))
                for height, width in re.findall(r"^(\d+)\t(\d+)\s*$", problem, re.M)
            ]
            if len(sizes) != count:
                raise ValueError(f"{file} has {len(sizes)} items instead of {count}")
            problems[f"C{number}P{index}"] = make_data(strip_width, sizes)
    return problems


def make_data(strip_width: int, sizes: list[tuple[int, int]]) -> Data:
    """Count items of the same size, and list the two ways to turn each item."""
    # An item of 2 x 12 is the same as an item of 12 x 2.
    counts = pd.Series([tuple(sorted(size)) for size in sizes]).value_counts(sort=False)
    shapes = []
    for item, (short, long) in enumerate(counts.index, start=1):
        for width, height in dict.fromkeys([(short, long), (long, short)]):
            if width <= strip_width:
                shapes.append((len(shapes) + 1, item, width, height))
    area = sum(width * height for width, height in sizes)
    return Data(
        strip_width=strip_width,
        lowest_height=math.ceil(area / strip_width),
        max_height=stack_in_rows(strip_width, sizes),
        items=pd.DataFrame({"item": range(1, len(counts) + 1), "count": counts.values}),
        shapes=pd.DataFrame(shapes, columns=["shape", "item", "width", "height"]),
    )


def stack_in_rows(strip_width: int, sizes: list[tuple[int, int]]) -> int:
    """Return the height of a simple packing: rows of items, sorted by height."""
    # Lay each item on its long side if it fits.
    flat = [
        (long, short) if long <= strip_width else (short, long)
        for short, long in map(sorted, sizes)
    ]
    total_height, room = 0, 0
    for width, height in sorted(flat, key=lambda size: -size[1]):
        if width > room:
            # Start a new row. The first item of a row is the highest one.
            total_height += height
            room = strip_width
        room -= width
    return total_height


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for problem, data in load_file(file).items():
            count = data.items["count"].sum()
            print(f"{file}-{problem}", data.strip_width, count, data.max_height)
