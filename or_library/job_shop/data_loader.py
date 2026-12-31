"""Read the OR-Library job shop file into DataFrames."""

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
    # job, step, machine, duration: the steps of a job must be done in this order
    operations: pd.DataFrame


def load(name: str) -> Data:
    """Load an instance by name, such as ft06."""
    found = load_file("jobshop1")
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
    machines = list(range(1, machine_count + 1))
    operations = [
        # The file numbers the machines from 0. We start at 1.
        (job, step, row[2 * step - 2] + 1, row[2 * step - 1])
        for job, row in enumerate(rows, start=1)
        for step in range(1, len(row) // 2 + 1)
    ]
    data = Data(
        list(range(1, job_count + 1)),
        machines,
        pd.DataFrame(operations, columns=["job", "step", "machine", "duration"]),
    )
    visited = data.operations.groupby("job")["machine"].apply(sorted)
    if len(rows) != job_count or any(found != machines for found in visited):
        raise ValueError(f"In {name}, some jobs don't use each machine once")
    return data


def _is_numeric(words: list[str]) -> bool:
    return all(word.isdigit() for word in words)


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for file in instances.names(HERE):
        for name, data in load_file(file).items():
            print(name, len(data.jobs), len(data.machines))
