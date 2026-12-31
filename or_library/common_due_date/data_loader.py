"""Read OR-Library common due date problems into DataFrames.

Each file has several lists of jobs, and each list is used with four due dates. A name
such as sch10-3-0.4 stands for the third list in the file sch10, with a due date of 0.4
times the total processing time.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent
FACTORS = ("0.2", "0.4", "0.6", "0.8")


@dataclass(frozen=True)
class Data:
    due_date: int
    jobs: pd.DataFrame  # job, time, early_cost, late_cost


def load(name: str) -> Data:
    """Load a problem by name, such as sch10-3-0.4."""
    file, *rest = name.split("-")
    if len(rest) != 2 or not rest[0].isdigit() or rest[1] not in FACTORS:
        raise ValueError(f"Unknown problem {name}. Use a name such as sch10-3-0.4")
    number, factor = int(rest[0]), rest[1]
    lists = load_file(file)
    if not 1 <= number <= len(lists):
        raise ValueError(f"{file} has the lists 1 to {len(lists)}")
    jobs = lists[number - 1]
    # Calculate with whole numbers, so that rounding down is exact.
    tenths = round(10 * float(factor))
    return Data(due_date=int(jobs["time"].sum()) * tenths // 10, jobs=jobs)


def load_file(file: str) -> list[pd.DataFrame]:
    """Load all lists of jobs in a file."""
    path = instances.locate(HERE, file)
    numbers = [int(word) for word in path.read_text().split()]
    count, position = numbers[0], 1
    lists = []
    for _ in range(count):
        end = position + 1 + 3 * numbers[position]
        values = numbers[position + 1 : end]
        lists.append(
            pd.DataFrame(
                {
                    "job": range(1, numbers[position] + 1),
                    "time": values[::3],
                    "early_cost": values[1::3],
                    "late_cost": values[2::3],
                }
            )
        )
        position = end
    if position != len(numbers):
        raise ValueError(f"{path.name} doesn't match the number of lists and jobs")
    return lists


if __name__ == "__main__":
    # Read every list once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        print(file, [len(jobs) for jobs in load_file(file)])
