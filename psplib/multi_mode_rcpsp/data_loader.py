"""Read PSPLIB multi-mode files into DataFrames.

The instance example is a small one that we made up.
"""

from collections import defaultdict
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
    durations: pd.DataFrame  # job, mode, duration
    precedence: pd.DataFrame  # job, successor: the job ends before the successor starts
    usage: pd.DataFrame  # job, mode, resource, amount: needed in every period
    capacity: pd.DataFrame  # resource, capacity: available in every period
    spending: pd.DataFrame  # job, mode, resource, amount: needed once
    budget: pd.DataFrame  # resource, budget: available for the whole project
    windows: pd.DataFrame  # job, mode, time: the times at which the job can start


def load(name: str) -> Data:
    """Load an instance by name, such as j1010_1."""
    return prepare(read_project(name))


def read_project(name: str) -> psplib.Project:
    if name == "example":
        path = HERE / "data" / "example.mm"
    else:
        path = instances.locate(HERE, name)
    return psplib.read(path)


def prepare(project: psplib.Project) -> Data:
    # Leave out modes that need more of a resource than there is, in a period or in all.
    needs = project.usage.merge(project.capacity)
    impossible = needs[needs["amount"] > needs["capacity"]][["job", "mode"]]
    modes = drop_modes(project.modes, impossible)
    if set(modes["job"]) != set(project.jobs):
        raise ValueError("The project is impossible: a job needs more than there is.")
    usage = drop_modes(project.usage, impossible)

    in_budget = usage["resource"].isin(project.nonrenewable)
    usage, spending = usage[~in_budget], usage[in_budget]
    in_budget = project.capacity["resource"].isin(project.nonrenewable)
    capacity, budget = project.capacity[~in_budget], project.capacity[in_budget]

    # The shortest project can't take longer than a schedule that already works.
    choice = find_modes(modes, spending, budget)
    end = project.horizon
    if choice is not None:
        chosen = pd.DataFrame(choice.items(), columns=["job", "mode"])
        schedule = find_schedule(
            modes.merge(chosen)[["job", "duration"]],
            project.precedence,
            usage.merge(chosen)[["job", "resource", "amount"]],
            capacity,
        )
        end = schedule[project.jobs[-1]]
    return Data(
        jobs=project.jobs,
        times=list(range(end + 1)),
        durations=modes,
        precedence=project.precedence,
        usage=usage,
        capacity=capacity,
        spending=spending,
        budget=budget.rename(columns={"capacity": "budget"}),
        windows=find_windows(modes, project.precedence, end),
    )


def drop_modes(table: pd.DataFrame, impossible: pd.DataFrame) -> pd.DataFrame:
    """Return the rows of a table without some modes."""
    keys = pd.MultiIndex.from_frame(table[["job", "mode"]])
    return table[~keys.isin(pd.MultiIndex.from_frame(impossible))]


def find_modes(
    modes: pd.DataFrame, spending: pd.DataFrame, budget: pd.DataFrame
) -> dict[int, int] | None:
    """Try to find a mode for each job so that the budgets are enough.

    This starts with the fastest modes. Then it changes one mode at a time, always the
    one that helps most, until the budgets are enough. It returns None if no change
    helps, which doesn't mean that there is no solution.
    """
    limits = list(budget.itertuples(index=False, name=None))
    needs = defaultdict(int)
    for job, mode, resource, amount in spending.itertuples(index=False, name=None):
        needs[job, mode, resource] = amount

    def get_excess(choice: dict[int, int]) -> float:
        """Return how much is missing in the budgets, as a fraction of each budget."""
        return sum(
            max(sum(needs[job, mode, name] for job, mode in choice.items()) - limit, 0)
            / limit
            for name, limit in limits
        )

    fastest = modes.sort_values(["duration", "mode"]).groupby("job").head(1)
    choice = dict(fastest[["job", "mode"]].itertuples(index=False, name=None))
    options = list(modes[["job", "mode"]].itertuples(index=False, name=None))
    while (excess := get_excess(choice)) > 0:
        choice = min(({**choice, job: mode} for job, mode in options), key=get_excess)
        if get_excess(choice) >= excess:
            return None
    return choice


def find_windows(
    modes: pd.DataFrame, precedence: pd.DataFrame, end: int
) -> pd.DataFrame:
    """List when each job can start in each mode, if all others take their fastest."""
    fastest = modes.groupby("job")["duration"].min().to_dict()
    earliest = dict.fromkeys(fastest, 0)
    latest_end = dict.fromkeys(fastest, end)
    # Every job has a lower number than its successors, so one pass each way is enough.
    pairs = sorted(precedence.itertuples(index=False, name=None))
    for job, successor in pairs:
        earliest[successor] = max(earliest[successor], earliest[job] + fastest[job])
    for job, successor in reversed(pairs):
        latest_end[job] = min(
            latest_end[job], latest_end[successor] - fastest[successor]
        )

    windows = [
        (job, mode, time)
        for job, mode, duration in modes.itertuples(index=False, name=None)
        for time in range(earliest[job], latest_end[job] - duration + 1)
    ]
    return pd.DataFrame(windows, columns=["job", "mode", "time"])


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in instances.names(HERE):
        data = load(name)
        print(name, len(data.jobs), data.times[-1], len(data.windows))
