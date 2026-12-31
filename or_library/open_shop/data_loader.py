"""Make the open shop problems of Taillard from the seeds in the OR-Library file.

The file has no durations. It has a PASCAL program that makes them with a random number
generator, and two seeds for each problem. This module does the same in Python.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    jobs: list[int]
    machines: list[int]
    durations: pd.DataFrame  # job, machine, duration
    # The shortest schedule is between these two values. They are from 1992.
    lower_bound: int
    upper_bound: int


class RandomNumbers:
    """The random number generator of the PASCAL program."""

    def __init__(self, seed: int) -> None:
        self.seed = seed

    def draw(self, low: int, high: int) -> int:
        """Return a whole number from low to high."""
        self.seed = 16807 * self.seed % 2147483647
        return low + int(self.seed / 2147483647 * (high - low + 1))


def load(name: str) -> Data:
    """Load a problem by name, such as openshop-4x4-1."""
    file, _, problem = name.partition("-")
    problems = load_file(file)
    if problem not in problems:
        raise ValueError(f"Use a name such as {file}-4x4-1 or {file}-20x20-10")
    return problems[problem]


def load_file(file: str) -> dict[str, Data]:
    """Load all problems. A name such as 4x4-1 has the jobs, machines and a number."""
    text = instances.locate(HERE, file).read_text()
    # The data comes after the program. Each size has a title, and then one line for
    # each problem. A star after the third number means that it is the optimal value.
    titles = r"^\s*(\d+) jobs\s+(\d+) machines\s*$"
    _, *blocks = re.split(titles, text, flags=re.MULTILINE)
    problems = {}
    for jobs, machines, block in zip(
        blocks[::3], blocks[1::3], blocks[2::3], strict=True
    ):
        rows = re.findall(
            r"^\s*(\d+)\s+(\d+)\s+(\d+)\*?\s+(\d+)\s*$", block, flags=re.MULTILINE
        )
        for number, row in enumerate(rows, start=1):
            time_seed, machine_seed, upper_bound, lower_bound = map(int, row)
            problems[f"{jobs}x{machines}-{number}"] = Data(
                list(range(1, int(jobs) + 1)),
                list(range(1, int(machines) + 1)),
                make_durations(time_seed, machine_seed, int(jobs), int(machines)),
                lower_bound,
                upper_bound,
            )
    return problems


def make_durations(
    time_seed: int, machine_seed: int, job_count: int, machine_count: int
) -> pd.DataFrame:
    """Draw the duration and the machine of each operation."""
    times = RandomNumbers(time_seed)
    places = RandomNumbers(machine_seed)
    operations = [
        [times.draw(1, 99) for _ in range(machine_count)] for _ in range(job_count)
    ]
    rows = []
    for job, durations in enumerate(operations, start=1):
        # Shuffle the machines by exchanging each of them with a later one.
        machines = list(range(1, machine_count + 1))
        for i in range(machine_count):
            other = places.draw(i + 1, machine_count) - 1
            machines[i], machines[other] = machines[other], machines[i]
        rows += [(job, *row) for row in zip(machines, durations, strict=True)]
    return pd.DataFrame(rows, columns=["job", "machine", "duration"])


if __name__ == "__main__":
    # Make every problem once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for name, data in load_file(file).items():
            print(f"{file}-{name}", data.lower_bound, data.upper_bound)
