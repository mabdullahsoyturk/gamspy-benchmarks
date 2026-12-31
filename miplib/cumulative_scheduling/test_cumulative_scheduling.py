from itertools import product
from math import inf

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.cumulative_scheduling.data_loader import Data, load
from miplib.cumulative_scheduling.gamspy_model import (
    OBJECTIVES,
    build_model,
    get_starts,
    solve,
)


def check(data: Data, starts: pd.Series) -> dict[str, int] | None:
    """Return both objective values, or None if the schedule isn't possible."""
    jobs = data.jobs
    ends = starts + jobs["duration"]
    if (starts < jobs["release"]).any() or (ends > jobs["due"]).any():
        return None
    for time in range(data.end + 1):
        if jobs["use"][(starts <= time) & (time < ends)].sum() > data.capacity:
            return None
    delay = (jobs["weight"] * (starts - jobs["release"])).sum()
    return {"makespan": ends.max(), "delay": delay}


def find_best(data: Data, objective: str) -> float:
    """Return the best value, without the model.

    Starting the jobs earlier never makes a schedule worse. So it is enough to try all
    orders of the jobs, and to start each job as early as possible in this order.
    """
    jobs = list(data.jobs.itertuples(index=False, name=None))
    best = inf

    def add(left: frozenset, used: tuple[int, ...], value: int) -> None:
        nonlocal best
        if value >= best:
            return
        if not left:
            best = value
            return
        for job in left:
            duration, release, due, use, weight = jobs[job]
            for start in range(release, due - duration + 1):
                period = range(start, start + duration)
                if all(used[time] + use <= data.capacity for time in period):
                    now = [u + use * (t in period) for t, u in enumerate(used)]
                    delay = value + weight * (start - release)
                    makespan = max(value, start + duration)
                    new = makespan if objective == "makespan" else delay
                    add(left - {job}, tuple(now), new)
                    break

    add(frozenset(range(len(jobs))), (0,) * (data.end + 1), 0)
    return best


@pytest.mark.parametrize(("objective", "value"), [("makespan", 25), ("delay", 96)])
def test_example(objective: str, value: int):
    data = load()
    assert find_best(data, objective) == value
    solve_and_check(data, objective, Proven(value, "our own solve", integer=True))


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "objective", "value"),
    [
        ("csched-005-raw", "makespan", 173),
        ("csched-005-raw", "delay", 74),
        ("csched-001-raw", "makespan", 185),
        ("csched-001-raw", "delay", 151),
    ],
)
def test_published(name: str, objective: str, value: int):
    reference = Published(value, "CuSPLIB [1]", integer=True)
    solve_and_check(load(name), objective, reference)


@pytest.mark.parametrize("objective", OBJECTIVES)
def test_small_schedule(objective: str):
    """Compare with all schedules of four jobs."""
    data = Data(
        end=9,
        capacity=5,
        jobs=pd.DataFrame(
            {
                "duration": [3, 2, 4, 3],
                "release": [0, 0, 1, 2],
                # Without the due time of job a, the lowest delay would be 8 and not 12.
                "due": [4, 9, 9, 9],
                "use": [3, 3, 2, 4],
                "weight": [1, 2, 3, 2],
            },
            index=["a", "b", "c", "d"],
        ),
    )
    jobs = data.jobs
    possible = (
        range(release, due - duration + 1)
        for release, due, duration in zip(
            jobs["release"], jobs["due"], jobs["duration"], strict=True
        )
    )
    starts = (pd.Series(choice, jobs.index) for choice in product(*possible))
    best = min(values[objective] for start in starts if (values := check(data, start)))
    solve_and_check(data, objective, Proven(best, "all schedules", integer=True))


def solve_and_check(data: Data, objective: str, reference: Proven | Published):
    model = build_model(data, objective)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)
    starts = get_starts(model)
    assert starts.index.is_unique
    values = check(data, starts.reindex(data.jobs.index))
    assert values[objective] == reference.value
