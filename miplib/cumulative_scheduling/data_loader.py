"""Data of the cumulative scheduling problem.

The first line of a file has the number of jobs, the last time and the capacity. Each
other line has a job: its duration, release time, due time, use of the capacity and
weight.

The instance example is a small one that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common.instances import locate

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    end: int  # last time
    capacity: int
    jobs: pd.DataFrame  # columns duration, release, due, use, weight


def load(name: str = "example") -> Data:
    path = HERE / "data" / "example.dat" if name == "example" else locate(HERE, name)
    lines = path.read_text().splitlines()
    rows = [[int(value) for value in line.split()] for line in lines if line.strip()]
    (count, end, capacity), *jobs = rows
    if len(jobs) != count:
        raise ValueError(f"{name} has {len(jobs)} jobs instead of {count}")
    return Data(
        end=end,
        capacity=capacity,
        jobs=pd.DataFrame(
            jobs,
            index=[f"job-{number}" for number in range(1, count + 1)],
            columns=["duration", "release", "due", "use", "weight"],
        ),
    )
