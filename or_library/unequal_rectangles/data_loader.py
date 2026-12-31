"""Read OR-Library files with rectangles or squares into DataFrames.

Each file has three container radii. A name such as rect1-2 stands for the second one.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    radius: float  # radius of the circular container
    rectangles: pd.DataFrame  # rectangle, length, width


def load(name: str) -> Data:
    """Load a problem by name, such as rect1-2."""
    file, _, number = name.partition("-")
    if number not in ("1", "2", "3"):
        raise ValueError(f"Use {file}-1, {file}-2 or {file}-3")
    path = instances.locate(HERE, file)
    count, *numbers = path.read_text().split()
    sizes = [float(size) for size in numbers[3:]]
    if file.startswith("square"):
        lengths = widths = sizes
    else:
        lengths, widths = sizes[::2], sizes[1::2]
    if not len(lengths) == len(widths) == int(count):
        raise ValueError(f"{path.name} doesn't have {count} rectangles")
    return Data(
        radius=float(numbers[int(number) - 1]),
        rectangles=pd.DataFrame(
            {
                "rectangle": range(1, int(count) + 1),
                "length": lengths,
                "width": widths,
            }
        ),
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for number in (1, 2, 3):
            data = load(f"{file}-{number}")
            print(f"{file}-{number}", data.radius, len(data.rectangles))
