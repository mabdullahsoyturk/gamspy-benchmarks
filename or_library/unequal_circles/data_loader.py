"""Read OR-Library files with circles into DataFrames.

Each file has three container radii. A name such as circle1-2 stands for the second one.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    container_radius: float
    circles: pd.DataFrame  # circle, radius


def load(name: str) -> Data:
    """Load a problem by name, such as circle1-2."""
    file, _, number = name.partition("-")
    if number not in ("1", "2", "3"):
        raise ValueError(f"Use {file}-1, {file}-2 or {file}-3")
    path = instances.locate(HERE, file)
    count, *numbers = path.read_text().split()
    radii = [float(radius) for radius in numbers[3:]]
    if len(radii) != int(count):
        raise ValueError(f"{path.name} has {len(radii)} circles instead of {count}")
    return Data(
        container_radius=float(numbers[int(number) - 1]),
        circles=pd.DataFrame({"circle": range(1, len(radii) + 1), "radius": radii}),
    )


if __name__ == "__main__":
    # Read every problem once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for number in (1, 2, 3):
            data = load(f"{file}-{number}")
            print(f"{file}-{number}", data.container_radius, len(data.circles))
