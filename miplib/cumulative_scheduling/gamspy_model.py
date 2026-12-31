"""Choose start times so that the running jobs never use too much of the capacity."""

import sys

import gamspy as gp
import pandas as pd

from miplib.cumulative_scheduling.data_loader import Data, load

OBJECTIVES = ("makespan", "delay")


def build_model(data: Data, objective: str = "makespan") -> gp.Model:
    if objective not in OBJECTIVES:
        raise ValueError(f"The objective must be one of {OBJECTIVES}")
    m = gp.Container()

    # Sets
    j = gp.Set(m, "j", records=data.jobs.index, description="jobs")
    t = gp.Set(m, "t", records=range(data.end + 1), description="times")
    s = gp.Alias(m, "s", alias_with=t)

    # Parameters
    duration, release, due, use, weight = (
        gp.Parameter(m, name, domain=j, records=data.jobs[name], description=text)
        for name, text in (
            ("duration", "time that the job needs"),
            ("release", "earliest start"),
            ("due", "latest end"),
            ("use", "capacity that the job uses"),
            ("weight", "cost of each time step of delay"),
        )
    )
    can_start = gp.Set(m, "can_start", domain=[j, t], description="possible starts")
    can_start[j, t] = (t.val >= release[j]) & (t.val + duration[j] <= due[j])

    # Variables
    start = gp.Variable(
        m,
        "start",
        type="binary",
        domain=[j, t],
        description="1 if the job starts at this time",
    )

    # Equations
    once = gp.Equation(m, "once", domain=j, description="each job starts once")
    once[j] = gp.Sum(can_start[j, t], start[j, t]) == 1
    # A job runs at time t if it starts at t or less than its duration before t.
    runs = can_start[j, s] & (s.val <= t.val) & (s.val > t.val - duration[j])
    limit = gp.Equation(m, "limit", domain=t, description="capacity at each time")
    limit[t] = gp.Sum(gp.Domain(j, s).where[runs], use[j] * start[j, s]) <= (
        data.capacity
    )
    equations = [once, limit]

    if objective == "makespan":
        makespan = gp.Variable(
            m, "makespan", type="positive", description="end of the last job"
        )
        last = gp.Equation(m, "last", domain=j, description="end of the job")
        last[j] = (
            gp.Sum(can_start[j, t], (t.val + duration[j]) * start[j, t]) <= makespan
        )
        equations.append(last)
        total = 1 * makespan
    else:
        total = gp.Sum(can_start[j, t], weight[j] * (t.val - release[j]) * start[j, t])

    return gp.Model(
        m,
        "cumulative_scheduling",
        equations=equations,
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=total,
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_starts(model: gp.Model) -> pd.Series:
    """Return the start time of each job."""
    records = model.container["start"].records
    chosen = records[records["level"] > 0.5]
    return chosen.set_index("j")["t"].astype(int)


def main(name: str = "example", objective: str = "makespan") -> None:
    data = load(name)
    model = build_model(data, objective)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"{objective.capitalize()}: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    for job, start in get_starts(model).items():
        print(f"{job}: {start} to {start + data.jobs['duration'][job]}")


if __name__ == "__main__":
    main(*sys.argv[1:])
