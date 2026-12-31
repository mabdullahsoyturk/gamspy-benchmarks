"""Read PSPLIB files: single-mode (.sm) and multi-mode (.mm) projects.

A project consists of jobs that need time and resources. The first and last job are
dummies that mark its start and end. A multi-mode job can be done in different ways,
called modes, each with its own duration and resource usage.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class Project:
    jobs: list[int]
    horizon: int  # number of periods that is always enough if the project is feasible
    precedence: pd.DataFrame  # job, successor: the job ends before the successor starts
    modes: pd.DataFrame  # job, mode, duration
    usage: pd.DataFrame  # job, mode, resource, amount: only amounts above zero
    capacity: pd.DataFrame  # resource, capacity

    # Renewable resources, R1, R2, ..., are available again in every period.
    # Nonrenewable ones, N1, N2, ..., have a budget for the whole project.
    @property
    def renewable(self) -> list[str]:
        return [name for name in self.capacity["resource"] if name.startswith("R")]

    @property
    def nonrenewable(self) -> list[str]:
        return [name for name in self.capacity["resource"] if name.startswith("N")]


def read(path: Path) -> Project:
    lines = path.read_text(encoding="latin-1").splitlines()
    header = dict(line.split(":", 1) for line in lines if ":" in line)
    header = {key.strip(" -"): value.split() for key, value in header.items()}
    if header["doubly constrained"][0] != "0":
        raise ValueError(f"{path.name} has doubly constrained resources")

    precedence, mode_count = [], {}
    for line in _section(lines, "PRECEDENCE RELATIONS:"):
        job, mode_count[job], count, *successors = map(int, line.split())
        if len(successors) != count:
            raise ValueError(f"{path.name}: job {job} should have {count} successors")
        precedence += [(job, successor) for successor in successors]

    names, capacities = _section(lines, "RESOURCEAVAILABILITIES:", skip=0)
    resources = _resource_names(names)
    capacity = list(zip(resources, map(int, capacities.split()), strict=True))

    modes, usage = [], []
    for line in _section(lines, "REQUESTS/DURATIONS:", skip=2):
        numbers = [int(number) for number in line.split()]
        # Only the first line of a job gives its number.
        if len(numbers) == len(resources) + 3:
            job = numbers.pop(0)
        mode, duration, *amounts = numbers
        modes.append((job, mode, duration))
        usage += [
            (job, mode, resource, amount)
            for resource, amount in zip(resources, amounts, strict=True)
            if amount > 0
        ]

    project = Project(
        jobs=list(mode_count),
        horizon=int(header["horizon"][0]),
        precedence=pd.DataFrame(precedence, columns=["job", "successor"]),
        modes=pd.DataFrame(modes, columns=["job", "mode", "duration"]),
        usage=pd.DataFrame(usage, columns=["job", "mode", "resource", "amount"]),
        capacity=pd.DataFrame(capacity, columns=["resource", "capacity"]),
    )
    if project.modes["job"].value_counts().to_dict() != mode_count:
        raise ValueError(f"{path.name}: a job has the wrong number of modes")
    return project


def _section(lines: list[str], title: str, skip: int = 1) -> list[str]:
    """Return the lines of a section, without its title and column headings."""
    start = lines.index(title) + 1 + skip
    end = next(n for n in range(start, len(lines)) if lines[n].startswith("*"))
    return lines[start:end]


def _resource_names(line: str) -> list[str]:
    """Turn a heading such as "R 1  R 2  N 1" into R1, R2, N1."""
    parts = line.split()
    return [kind + number for kind, number in zip(parts[::2], parts[1::2], strict=True)]
