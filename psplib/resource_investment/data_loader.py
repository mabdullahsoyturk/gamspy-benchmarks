"""Read resource investment problems (RIP/max) into DataFrames.

The three archives have 270 projects each, in files such as RIP1.SCH.
The instance example is a small one that we made up.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

from common import instances

HERE = Path(__file__).parent
PROJECTS = 270  # in each archive


@dataclass(frozen=True)
class Data:
    jobs: list[int]  # the first and last job mark the start and end of the project
    deadline: int  # the last job must start at this time or earlier
    durations: pd.DataFrame  # job, duration
    lags: pd.DataFrame  # from, to, lag: "to" starts at least "lag" after "from" starts
    usage: pd.DataFrame  # job, resource, amount: needed in every period of the job
    costs: pd.DataFrame  # resource, cost: for each unit of the resource
    windows: pd.DataFrame  # job, time: the times at which the job can start


def load(name: str) -> Data:
    """Load an instance by name, such as j10-rip1: project 1 in the archive j10."""
    if name == "example":
        return parse((HERE / "data" / "example.sch").read_text())
    archive, _, project = name.partition("-")
    with ZipFile(instances.locate(HERE, archive)) as files:
        return parse(files.read(f"{project.upper()}.SCH").decode())


def parse(text: str) -> Data:
    lines = [line.split() for line in text.splitlines() if line.strip()]
    count, resources, nonrenewable, both, deadline = map(int, lines[0])
    if nonrenewable or both:
        raise ValueError("The model only has renewable resources")
    jobs = list(range(count + 2))
    network, table = lines[1 : count + 3], lines[count + 3 : -1]

    # job, mode, number of successors, the successors, and their time lags in brackets
    lags = []
    for job, (number, mode, successors, *rest) in zip(jobs, network, strict=True):
        size = int(successors)
        if (int(number), int(mode), len(rest)) != (job, 1, 2 * size):
            raise ValueError(f"Job {job} has the wrong number of successors or modes")
        for successor, lag in zip(rest[:size], rest[size:], strict=True):
            lags.append((job, int(successor), int(re.fullmatch(r"\[(.+)\]", lag)[1])))

    # job, mode, duration, amount of each resource
    durations, usage = [], []
    names = [f"R{number}" for number in range(1, resources + 1)]
    for job, row in zip(jobs, table, strict=True):
        number, _, duration, *amounts = map(int, row)
        if number != job:
            raise ValueError(f"The data of job {job} is missing")
        durations.append((job, duration))
        usage += [
            (job, resource, amount)
            for resource, amount in zip(names, amounts, strict=True)
            if amount > 0
        ]
    costs = list(zip(names, map(int, lines[-1]), strict=True))
    lags = pd.DataFrame(lags, columns=["from", "to", "lag"])
    return Data(
        jobs=jobs,
        deadline=deadline,
        durations=pd.DataFrame(durations, columns=["job", "duration"]),
        lags=lags,
        usage=pd.DataFrame(usage, columns=["job", "resource", "amount"]),
        costs=pd.DataFrame(costs, columns=["resource", "cost"]),
        windows=find_windows(len(jobs), lags, deadline),
    )


def find_windows(count: int, lags: pd.DataFrame, deadline: int) -> pd.DataFrame:
    """List when each job can start, considering only the time lags and the deadline."""
    # longest[i, j]: job j starts at least this long after job i starts
    longest = np.full((count, count), -np.inf)
    np.fill_diagonal(longest, 0)
    longest[lags["from"], lags["to"]] = lags["lag"]
    # The project starts at time 0, and no job starts earlier. The lags in the files
    # make every job end before the project does.
    longest[0] = np.maximum(longest[0], 0)
    longest[-1, 0] = -deadline
    for k in range(count):
        longest = np.maximum(longest, longest[:, [k]] + longest[k])
    if longest.diagonal().any():
        raise ValueError("The time lags contradict each other or the deadline")
    windows = [
        (job, time)
        for job in range(count)
        for time in range(int(longest[0, job]), int(-longest[job, 0]) + 1)
    ]
    return pd.DataFrame(windows, columns=["job", "time"])


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for archive in instances.names(HERE):
        for number in range(1, PROJECTS + 1):
            data = load(f"{archive}-rip{number}")
            print(archive, number, len(data.jobs), data.deadline, len(data.windows))
