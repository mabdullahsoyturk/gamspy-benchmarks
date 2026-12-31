"""Read PSPLIB single-mode files into DataFrames.

The instance example is a small one that we made up.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from common import instances, psplib
from psplib.single_mode_rcpsp.schedule import find_schedule

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    jobs: list[int]  # the first and last job mark the start and end of the project
    times: list[int]  # 0, 1, ..., up to the end of a schedule that is known to work
    durations: pd.DataFrame  # job, duration
    precedence: pd.DataFrame  # job, successor: the job ends before the successor starts
    usage: pd.DataFrame  # job, resource, amount: needed in every period of the job
    capacity: pd.DataFrame  # resource, capacity
    windows: pd.DataFrame  # job, time: the times at which the job can start


def load(name: str) -> Data:
    """Load an instance by name, such as j301_1."""
    if name == "example":
        path = HERE / "data" / "example.sm"
    else:
        path = instances.locate(HERE, name)
    project = psplib.read(path)
    durations = project.modes[["job", "duration"]]
    usage = project.usage[["job", "resource", "amount"]]

    # The shortest project can't take longer than a schedule that already works.
    schedule = find_schedule(durations, project.precedence, usage, project.capacity)
    end = schedule[project.jobs[-1]]
    return Data(
        jobs=project.jobs,
        times=list(range(end + 1)),
        durations=durations,
        precedence=project.precedence,
        usage=usage,
        capacity=project.capacity,
        windows=_start_windows(durations, project.precedence, end),
    )


def _start_windows(
    durations: pd.DataFrame, precedence: pd.DataFrame, end: int
) -> pd.DataFrame:
    """List when each job can start, considering only the jobs before and after it."""
    duration = dict(durations.itertuples(index=False, name=None))
    earliest = dict.fromkeys(duration, 0)
    latest = {job: end - length for job, length in duration.items()}
    # Every job has a lower number than its successors, so one pass each way is enough.
    pairs = sorted(precedence.itertuples(index=False, name=None))
    for job, successor in pairs:
        earliest[successor] = max(earliest[successor], earliest[job] + duration[job])
    for job, successor in reversed(pairs):
        latest[job] = min(latest[job], latest[successor] - duration[job])

    windows = [
        (job, time)
        for job in duration
        for time in range(earliest[job], latest[job] + 1)
    ]
    return pd.DataFrame(windows, columns=["job", "time"])


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.jobs), data.times[-1], len(data.windows))
