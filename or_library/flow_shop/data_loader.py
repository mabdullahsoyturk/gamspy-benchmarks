"""Read the OR-Library flow shop file into DataFrames."""

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    jobs: list[int]
    machines: list[int]  # in the order in which every job uses them
    durations: pd.DataFrame  # job, machine, duration


def load(name: str) -> Data:
    """Load an instance by name, such as car1."""
    found = load_file("flowshop1")
    if name not in found:
        raise ValueError(f"Use one of these: {', '.join(found)}")
    return found[name]


def load_file(file: str) -> dict[str, Data]:
    """Load all instances in a file."""
    text = instances.locate(HERE, file).read_text()
    names = re.findall(r"^\s*instance (\w+)\s*$", text, flags=re.MULTILINE)
    blocks = re.split(r"^\s*instance \w+\s*$", text, flags=re.MULTILINE)[1:]
    return {
        name: _read_instance(name, block)
        for name, block in zip(names, blocks, strict=True)
    }


def _read_instance(name: str, block: str) -> Data:
    """Read the numbers after the description: one line for each job.

    A line has the machine and the duration of each step.
    """
    lines = [line.split() for line in block.splitlines()]
    rows = [list(map(int, line)) for line in lines if line and _is_numeric(line)]
    [job_count, machine_count], *rows = rows
    if len(rows) != job_count:
        raise ValueError(f"{name} has {len(rows)} jobs instead of {job_count}")
    if any(row[::2] != list(range(machine_count)) for row in rows):
        raise ValueError(f"In {name}, some jobs don't use the machines in order")
    return Data(
        list(range(1, job_count + 1)),
        list(range(1, machine_count + 1)),
        pd.DataFrame(
            [
                (job, machine, duration)
                for job, row in enumerate(rows, start=1)
                for machine, duration in enumerate(row[1::2], start=1)
            ],
            columns=["job", "machine", "duration"],
        ),
    )


def _is_numeric(words: list[str]) -> bool:
    return all(word.isdigit() for word in words)


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for name, data in load_file(file).items():
            print(name, len(data.jobs), len(data.machines))
