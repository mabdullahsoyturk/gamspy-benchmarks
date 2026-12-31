"""Read OR-Library files for container loading with weight restrictions.

Each file contains 100 problems. A name such as wtpack1-44 stands for problem 44 in the
file wtpack1. The file example.txt has a small problem that we made up.
"""

from dataclasses import dataclass
from itertools import permutations
from pathlib import Path

import pandas as pd

from common import instances
from or_library.container_loading.data_loader import find_positions

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Box:
    sizes: tuple[int, int, int]  # in cm
    can_be_vertical: tuple[bool, bool, bool]
    count: int
    weight: float  # in kg
    # What a box can carry if this size is vertical, in kg per square cm
    strengths: tuple[float, float, float]


@dataclass(frozen=True)
class Data:
    container: tuple[int, int, int]  # length, width, height
    boxes: pd.DataFrame  # type, count
    # shape, type, length, width, height, pressure, strength: each way to turn a box.
    # The pressure is the weight on each square cm below the box, in grams. The strength
    # is the largest load that the box can carry on each square cm, in grams.
    shapes: pd.DataFrame
    # shape, x, y, z: where the left, front and lower side of each shape can be
    places: pd.DataFrame
    # It is enough to check overlaps and loads at these points.
    x_points: list[int]
    y_points: list[int]
    z_points: list[int]


def load(name: str) -> Data:
    """Load a problem by name, such as wtpack1-44."""
    file, _, number = name.partition("-")
    problems = load_file(file)
    if number not in problems:
        raise ValueError(f"Use {file}-1 to {file}-{len(problems)}")
    return make_data(*problems[number])


def load_file(file: str) -> dict[str, tuple[tuple[int, ...], list[Box]]]:
    """Read the container and the boxes of each problem in a file."""
    if file == "example":
        path = HERE / "data" / "example.txt"
    else:
        path = instances.locate(HERE, file)
    rows = [line.split() for line in path.read_text().splitlines() if line.strip()]
    problems = {}
    start = 0
    while start < len(rows):
        container = tuple(int(word) for word in rows[start])
        types = int(rows[start + 1][0])  # the other number is the volume of all boxes
        boxes = [_read_box(row) for row in rows[start + 2 : start + 2 + types]]
        if len(container) != 3 or len(boxes) != types:
            raise ValueError(f"Problem {len(problems) + 1} in {file} isn't complete")
        problems[str(len(problems) + 1)] = container, boxes
        start += 2 + types
    return problems


def _read_box(row: list[str]) -> Box:
    length, up1, width, up2, height, up3, count, weight, *strengths = row
    if len(strengths) != 3:
        raise ValueError(f"Expected 11 numbers for a type of box, but found {row}")
    return Box(
        (int(length), int(width), int(height)),
        (up1 == "1", up2 == "1", up3 == "1"),
        int(count),
        float(weight),
        tuple(float(strength) for strength in strengths),
    )


def make_data(container: tuple[int, ...], boxes: list[Box]) -> Data:
    """List how each box can be turned, and where it can be."""
    turned = {
        (
            box_type,
            *(box.sizes[axis] for axis in axes),
            1000 * box.weight / (box.sizes[axes[0]] * box.sizes[axes[1]]),
            1000 * box.strengths[axes[2]],
        )
        for box_type, box in enumerate(boxes, start=1)
        for axes in permutations(range(3))
        if box.can_be_vertical[axes[2]]
        and all(
            box.sizes[axis] <= limit
            for axis, limit in zip(axes, container, strict=True)
        )
    }
    shapes = pd.DataFrame(
        sorted(turned),
        columns=["type", "length", "width", "height", "pressure", "strength"],
    )
    shapes.insert(0, "shape", range(1, len(shapes) + 1))
    counts = [box.count for box in boxes]

    x_starts = _find_starts(container[0], shapes, "length", counts)
    y_starts = _find_starts(container[1], shapes, "width", counts)
    levels = _find_levels(container[2], shapes)
    places = [
        (shape.shape, x, y, z)
        for shape in shapes.itertuples()
        for x in x_starts[shape.length]
        for y in y_starts[shape.width]
        for z, strength in levels.items()
        if z + shape.height <= container[2] and shape.pressure <= strength
    ]
    return Data(
        container,
        pd.DataFrame({"type": range(1, len(boxes) + 1), "count": counts}),
        shapes,
        pd.DataFrame(places, columns=["shape", "x", "y", "z"]),
        _find_points(x_starts),
        _find_points(y_starts),
        sorted({z for *_, z in places}),
    )


def _find_starts(
    limit: int, shapes: pd.DataFrame, side: str, counts: list[int]
) -> dict[int, list[int]]:
    """List where a box can start along one side of the container, for each size.

    Boxes that start before a certain limit are pushed to the start of the container.
    The others are pushed to its end. We choose the limit that gives the shortest lists.
    """
    by_type = shapes.groupby("type")[side].apply(lambda sizes: sorted(set(sizes)))
    positions = find_positions(
        limit, [(sizes, counts[number - 1]) for number, sizes in by_type.items()]
    )

    def list_starts(split: int) -> dict[int, list[int]]:
        return {
            size: sorted(
                {
                    start
                    for start in positions
                    if start < split and start + size <= limit
                }
                | {
                    limit - size - gap
                    for gap in positions
                    if limit - size - gap >= split
                }
            )
            for size in sorted(set(shapes[side]))
        }

    return min(
        (list_starts(split) for split in range(1, limit + 1)),
        key=lambda starts: sum(len(places) for places in starts.values()),
    )


def _find_levels(limit: int, shapes: pd.DataFrame) -> dict[int, float]:
    """List the heights where a box can start: on the floor, or on top of another box.

    Return the strength of the strongest box that can be right below each height. Only
    that box matters. Boxes further down don't have to be below the new one, so they
    don't always carry it.
    """
    levels = {0: float("inf")}
    for level in range(limit):  # from low to high, so that each height is final here
        if level not in levels:
            continue
        for shape in shapes.itertuples():
            top = level + shape.height
            if shape.pressure <= levels[level] and top < limit:
                levels[top] = max(levels.get(top, 0), shape.strength)
    return dict(sorted(levels.items()))


def _find_points(starts: dict[int, list[int]]) -> list[int]:
    """List the points along one side where overlaps have to be checked.

    If every box over a point also lies over the next one, the first isn't needed.
    """
    boxes = {(start, start + size) for size in starts for start in starts[size]}
    points = sorted({start for start, _ in boxes})
    return [
        point
        for point, following in zip(points, [*points[1:], None], strict=True)
        if following is None or any(a <= point < b <= following for a, b in boxes)
    ]


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for number, (container, boxes) in load_file(file).items():
            print(f"{file}-{number}", container, len(boxes))
