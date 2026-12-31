"""Choose a machine and a start time for each task so that all jobs end early."""

import sys
from itertools import pairwise

import gamspy as gp
import pandas as pd

from miplib.flexible_job_shop.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    tasks = [task for job in data.jobs.values() for task in job]
    # All tasks one after the other, each on its slowest machine, end at this time.
    horizon = float(data.options.groupby("task")["duration"].max().sum())

    # Sets
    i = gp.Set(m, "i", records=tasks, description="tasks")
    j = gp.Alias(m, "j", alias_with=i)
    k = gp.Set(
        m, "k", records=sorted(set(data.options["machine"])), description="machines"
    )
    follows = gp.Set(
        m,
        "follows",
        domain=[i, j],
        records=[step for job in data.jobs.values() for step in pairwise(job)],
        description="task j is the next one of the job after task i",
    )
    same_job = gp.Set(
        m,
        "same_job",
        domain=[i, j],
        records=[(a, b) for job in data.jobs.values() for a in job for b in job],
        description="both tasks are in the same job",
    )

    # Parameters
    duration = gp.Parameter(
        m,
        "duration",
        domain=[i, k],
        records=data.options,
        description="duration of the task on this machine",
    )
    can = gp.Set(m, "can", domain=[i, k], description="the task can use the machine")
    can[i, k] = duration[i, k] > 0
    pair = gp.Set(
        m,
        "pair",
        domain=[i, j],
        description="two tasks of different jobs that can use the same machine",
    )
    pair[i, j] = (
        (gp.Ord(i) < gp.Ord(j)) & ~same_job[i, j] & gp.Sum(k, can[i, k] & can[j, k])
    )

    # Variables
    start = gp.Variable(
        m, "start", type="positive", domain=i, description="start of the task"
    )
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[i, k],
        description="1 if the task uses the machine",
    )
    first = gp.Variable(
        m,
        "first",
        type="binary",
        domain=[i, j],
        description="1 if task i is before task j, 0 if it is after it",
    )
    makespan = gp.Variable(
        m, "makespan", type="positive", description="end of the last job"
    )
    makespan.up = horizon

    # Equations
    end = start[i] + gp.Sum(can[i, k], duration[i, k] * use[i, k])
    one = gp.Equation(m, "one", domain=i, description="each task uses one machine")
    one[i] = gp.Sum(can[i, k], use[i, k]) == 1
    order = gp.Equation(m, "order", domain=[i, j], description="order in a job")
    order[follows[i, j]] = start[j] >= end
    last = gp.Equation(m, "last", domain=i, description="end of the task")
    last[i] = end <= makespan
    # These two matter only if both tasks use the machine.
    before = gp.Equation(
        m, "before", domain=[i, j, k], description="task i ends before j starts"
    )
    before[pair[i, j], k].where[can[i, k] & can[j, k]] = start[i] + duration[
        i, k
    ] <= start[j] + horizon * (3 - first[i, j] - use[i, k] - use[j, k])
    after = gp.Equation(
        m, "after", domain=[i, j, k], description="task j ends before i starts"
    )
    after[pair[i, j], k].where[can[i, k] & can[j, k]] = start[j] + duration[
        j, k
    ] <= start[i] + horizon * (2 + first[i, j] - use[i, k] - use[j, k])

    return gp.Model(
        m,
        "flexible_job_shop",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=1 * makespan,
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_schedule(model: gp.Model) -> pd.DataFrame:
    """Return the machine and the start of each task."""
    use = model.container["use"].records
    start = model.container["start"].records.set_index("i")["level"]
    chosen = use[use["level"] > 0.5].set_index("i")
    return pd.DataFrame({"machine": chosen["k"].astype(str), "start": start.round()})


def main(name: str = "easy01") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Makespan: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    schedule = get_schedule(model)
    for job, tasks in data.jobs.items():
        print(job)
        for task, (machine, start) in schedule.loc[tasks].iterrows():
            print(f"  {task} starts at {start:.0f} on {machine}")


if __name__ == "__main__":
    main(*sys.argv[1:])
