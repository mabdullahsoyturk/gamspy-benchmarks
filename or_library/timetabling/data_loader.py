"""Read OR-Library timetabling files into DataFrames."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    size: int  # number of classes, of teachers and of rooms
    periods: int
    lessons: pd.DataFrame  # class, teacher, room, lessons: only numbers above zero


def load(name: str) -> Data:
    """Load an instance by name, such as hdtt4."""
    numbers = np.array(instances.locate(HERE, name).read_text().split(), dtype=int)

    # The file has one table per room, with a row for each class and a column for each
    # teacher. All instances have as many classes and teachers as rooms.
    size = round(len(numbers) ** (1 / 3))
    room, class_, teacher = np.indices((size, size, size)).reshape(3, -1) + 1
    lessons = pd.DataFrame(
        {"class": class_, "teacher": teacher, "room": room, "lessons": numbers}
    )
    # Every class, teacher and room is busy in every period.
    return Data(
        size=size,
        periods=int(numbers.sum()) // size,
        lessons=lessons[lessons["lessons"] > 0],
    )


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, data.size, data.periods, data.lessons["lessons"].sum())
