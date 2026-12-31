from itertools import pairwise, permutations, product

import gamspy as gp
import pandas as pd

from common.reference import Proven, Published
from miplib.flexible_job_shop.data_loader import Data, load
from miplib.flexible_job_shop.gamspy_model import build_model, get_schedule, solve


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)

    schedule = get_schedule(model)
    durations = data.options.set_index(["task", "machine"])["duration"]
    schedule["end"] = [
        row.start + durations[task, row.machine] for task, row in schedule.iterrows()
    ]
    assert schedule["start"].min() >= 0
    assert schedule["end"].max() == reference.value
    for tasks in data.jobs.values():
        for one, two in pairwise(tasks):
            assert schedule["end"][one] <= schedule["start"][two]
    for _, group in schedule.groupby("machine"):
        for (_, one), (_, two) in pairwise(group.sort_values("start").iterrows()):
            assert one["end"] <= two["start"]


def test_flexible_job_shop():
    check(load(), Published(253, "MIPLIB 2017, fjspeasy01i", integer=True))


def compute_makespan(data: Data) -> int:
    """Try all machines and all orders, and start each task as early as possible."""
    choices = {
        task: list(group[["machine", "duration"]].itertuples(index=False, name=None))
        for task, group in data.options.groupby("task")
    }
    job_of = {task: job for job, tasks in data.jobs.items() for task in tasks}
    orders = [
        order
        for order in permutations(job_of)
        if all(
            order.index(one) < order.index(two)
            for tasks in data.jobs.values()
            for one, two in pairwise(tasks)
        )
    ]
    best = None
    for chosen in product(*choices.values()):
        option = dict(zip(choices, chosen, strict=True))
        for order in orders:
            free: dict[str, int] = {}
            for task in order:
                machine, duration = option[task]
                job = job_of[task]
                end = max(free.get(machine, 0), free.get(job, 0)) + duration
                free[machine] = free[job] = end
            makespan = max(free.values())
            best = makespan if best is None else min(best, makespan)
    return best


def test_all_schedules():
    data = Data(
        jobs={"job-1": ["a", "b"], "job-2": ["c", "d"], "job-3": ["e"]},
        options=pd.DataFrame(
            [
                ("a", "m1", 4),
                ("a", "m2", 6),
                ("b", "m1", 3),
                ("c", "m1", 5),
                ("c", "m2", 4),
                ("d", "m1", 2),
                ("d", "m2", 5),
                ("e", "m1", 6),
                # A slow machine that is not chosen must not limit the schedule.
                ("e", "m2", 70),
            ],
            columns=["task", "machine", "duration"],
        ),
    )
    best = compute_makespan(data)
    check(data, Proven(best, "all schedules", integer=True))
