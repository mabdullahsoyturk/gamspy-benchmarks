"""Read OR-Library container loading files into DataFrames.

Each file contains several problems. A name such as thpack9-7 stands for problem 7
in the file thpack9.
"""

import math
from dataclasses import dataclass
from itertools import permutations
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent

# In these files, each problem has the seed of a random number generator.
WITH_SEED = {f"thpack{number}" for number in range(1, 8)}
# In this file, all boxes must be loaded, into as few containers as possible. In the
# other files, there is one container, and it should be filled as well as possible.
SEVERAL_CONTAINERS = "thpack9"


@dataclass(frozen=True)
class Data:
    container: tuple[int, int, int]  # length, width, height
    load_all: bool  # True to load all boxes, False to load as much as possible
    max_containers: int
    boxes: pd.DataFrame  # type, count
    shapes: pd.DataFrame  # shape, type, length, width, height: each way to turn a box
    # Where the left, front and lower side of a box can be
    x_positions: list[int]
    y_positions: list[int]
    z_positions: list[int]


def load(name: str) -> Data:
    """Load a problem by name, such as thpack9-7."""
    file, _, number = name.partition("-")
    problems = load_file(file)
    if number not in problems:
        raise ValueError(f"Use {file}-1 to {file}-{len(problems)}")
    return problems[number]


def load_file(file: str) -> dict[str, Data]:
    """Load all problems in a file, such as thpack9."""
    text = instances.locate(HERE, file).read_text()
    rows = [[int(word) for word in line.split()] for line in text.splitlines()]
    rows = [row for row in rows if row]
    problems = {}
    start = 1  # the first row has the number of problems
    while start < len(rows):
        [number, *seed], container, [types] = rows[start : start + 3]
        if len(seed) != (file in WITH_SEED):
            raise ValueError(f"Problem {number} in {file} has an unknown format")
        problems[str(number)] = make_data(
            tuple(container),
            [_read_box(row) for row in rows[start + 3 : start + 3 + types]],
            load_all=file == SEVERAL_CONTAINERS,
        )
        start += 3 + types
    if len(problems) != rows[0][0]:
        raise ValueError(f"{file} has {len(problems)} problems instead of {rows[0][0]}")
    return problems


def _read_box(row: list[int]) -> tuple[tuple[int, ...], tuple[bool, ...], int]:
    """Return the three sizes, which of them can be vertical, and the number of boxes.

    A row has the type, each size with a 0 or 1 for whether it can be vertical, and the
    number of boxes.
    """
    if len(row) == 7:
        # In problems 18, 19 and 20 of thpack9, the 0 or 1 of the second size is missing
        # for one type. It is 1 everywhere else in the file.
        row = [*row[:4], 1, *row[4:]]
    _, length, up1, width, up2, height, up3, count = row
    return (length, width, height), (up1 == 1, up2 == 1, up3 == 1), count


def make_data(
    container: tuple[int, ...],
    boxes: list[tuple[tuple[int, ...], tuple[bool, ...], int]],
    load_all: bool,
) -> Data:
    """List how each box can be turned, and where boxes can be."""
    shapes = []
    max_containers = 0
    for box_type, (sizes, can_be_vertical, count) in enumerate(boxes, start=1):
        turned = {
            tuple(sizes[axis] for axis in axes)
            for axes in permutations(range(3))
            if can_be_vertical[axes[2]]
        }
        fitting = sorted(
            shape
            for shape in turned
            if all(size <= limit for size, limit in zip(shape, container, strict=True))
        )
        if not fitting:
            raise ValueError(f"Boxes of type {box_type} don't fit in the container")
        shapes += [(box_type, *shape) for shape in fitting]
        # This many containers are certainly enough: each container has boxes of one
        # type, all turned the same.
        per_container = max(
            math.prod(
                limit // size for size, limit in zip(shape, container, strict=True)
            )
            for shape in fitting
        )
        max_containers += math.ceil(count / per_container)

    counts = [count for _, _, count in boxes]
    table = pd.DataFrame(shapes, columns=["type", "length", "width", "height"])
    table.insert(0, "shape", range(1, len(table) + 1))
    positions = [
        find_positions(
            limit,
            [
                (sorted({shape[axis] for shape in shapes if shape[0] == number}), count)
                for number, count in enumerate(counts, start=1)
            ],
        )
        for axis, limit in enumerate(container, start=1)
    ]
    return Data(
        container,
        load_all,
        max_containers if load_all else 1,
        pd.DataFrame({"type": range(1, len(boxes) + 1), "count": counts}),
        table,
        *positions,
    )


def find_positions(limit: int, boxes: list[tuple[list[int], int]]) -> list[int]:
    """List the positions along one axis where a box can start.

    Each type has a list of possible sizes along this axis, and a number of boxes. Boxes
    can be pushed towards one corner until they touch another box or the side of the
    container. So they start at 0 or at a sum of sizes of other boxes.
    """
    smallest = min(min(sizes) for sizes, _ in boxes)
    positions = {0}
    for sizes, count in boxes:
        for _ in range(count):
            new = {
                start + size
                for start in positions
                for size in sizes
                if start + size <= limit - smallest
            }
            if new <= positions:
                break
            positions |= new
    return sorted(positions)


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for number, data in load_file(file).items():
            points = [
                len(positions)
                for positions in (data.x_positions, data.y_positions, data.z_positions)
            ]
            print(f"{file}-{number}", data.max_containers, len(data.shapes), points)
