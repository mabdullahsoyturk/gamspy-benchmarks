"""Read OR-Library shift minimization instances into DataFrames.

All instances are in one zip archive. A few small ones are also in the data folder.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from common import instances

HERE = Path(__file__).parent
ARCHIVE = "ptask"


@dataclass(frozen=True)
class Data:
    tasks: pd.DataFrame  # task, start, end
    workers: list[int]
    can_do: pd.DataFrame  # worker, task


def load(name: str) -> Data:
    """Load an instance by name, such as data_1_23_40_66."""
    path = HERE / "data" / f"{name}.dat"
    if path.exists():
        return parse(path.read_text())
    with ZipFile(instances.locate(HERE, ARCHIVE)) as archive:
        if f"{name}.dat" not in archive.namelist():
            raise ValueError(f"Unknown instance {name}. Try data_1_23_40_66")
        return parse(archive.read(f"{name}.dat").decode())


def names() -> list[str]:
    """Return the names of all instances, in the order of their numbers."""
    with ZipFile(instances.locate(HERE, ARCHIVE)) as archive:
        found = [Path(name).stem for name in archive.namelist()]
    return sorted(found, key=lambda name: int(name.split("_")[1]))


def parse(text: str) -> Data:
    """Read the tasks and the tasks that each worker can do.

    The file numbers the tasks from 0. We number them from 1.
    """
    lines = [line for line in text.splitlines() if line and not line.startswith("#")]
    if lines[0].replace(" ", "") != "Type=1":
        raise ValueError("Only files of type 1 are supported")
    task_count = _read_count(lines[1], "Jobs")
    worker_count = _read_count(lines[2 + task_count], "Qualifications")
    tasks = [[int(word) for word in line.split()] for line in lines[2 : 2 + task_count]]

    can_do = []
    rows = lines[3 + task_count :]
    if len(rows) != worker_count:
        raise ValueError(f"The file has {len(rows)} workers instead of {worker_count}")
    for worker, row in enumerate(rows, start=1):
        count, _, listed = row.partition(":")
        numbers = [int(word) for word in listed.split()]
        if len(numbers) != int(count):
            raise ValueError(f"Worker {worker} has {len(numbers)} tasks, not {count}")
        can_do += [(worker, number + 1) for number in numbers]

    return Data(
        pd.DataFrame(
            [(number, *times) for number, times in enumerate(tasks, start=1)],
            columns=["task", "start", "end"],
        ),
        list(range(1, worker_count + 1)),
        pd.DataFrame(can_do, columns=["worker", "task"]),
    )


def _read_count(line: str, label: str) -> int:
    match = re.fullmatch(rf"{label}\s*=\s*(\d+)\s*", line)
    if not match:
        raise ValueError(f"Expected the number of {label}, but found: {line}")
    return int(match[1])


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in names():
        data = load(name)
        print(name, len(data.workers), len(data.tasks), len(data.can_do))
