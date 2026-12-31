"""Common due date: schedule jobs on one machine close to a shared due date."""

import sys

import gamspy as gp

from or_library.common_due_date.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    jobs = data.jobs
    due = data.due_date
    # There is no reason to start after the due date, or to wait between two jobs.
    horizon = due + int(jobs["time"].sum())

    # Sets
    j = gp.Set(m, "j", records=jobs["job"], description="jobs")
    t = gp.Set(m, "t", records=range(horizon), description="time periods")
    s = gp.Alias(m, "s", t)

    # Parameters
    time = gp.Parameter(
        m,
        "time",
        domain=j,
        records=jobs[["job", "time"]],
        description="number of periods that job j takes",
    )
    early_cost = gp.Parameter(
        m,
        "early_cost",
        domain=j,
        records=jobs[["job", "early_cost"]],
        description="cost for each period that job j is finished before the due date",
    )
    late_cost = gp.Parameter(
        m,
        "late_cost",
        domain=j,
        records=jobs[["job", "late_cost"]],
        description="cost for each period that job j is finished after the due date",
    )
    can_start = gp.Set(
        m,
        "can_start",
        domain=[j, t],
        description="job j fits before the end of the last period if it starts in t",
    )
    can_start[j, t] = t.val + time[j] <= horizon
    cost = gp.Parameter(
        m,
        "cost",
        domain=[j, t],
        description="cost if job j starts in period t",
    )
    end = t.val + time[j]
    early = gp.math.Max(due - end, 0)
    late = gp.math.Max(end - due, 0)
    cost[can_start[j, t]] = early_cost[j] * early + late_cost[j] * late

    # Variables
    start = gp.Variable(
        m,
        "start",
        type="binary",
        domain=[j, t],
        description="1 if job j starts in period t",
    )

    # Equations
    start_once = gp.Equation(m, "start_once", domain=j)
    start_once[j] = gp.Sum(can_start[j, t], start[j, t]) == 1
    one_job = gp.Equation(
        m,
        "one_job",
        domain=t,
        description="at most one job is running in period t",
    )
    # A job is running in period t if it started in t or less than time[j] before it.
    running = (s.val <= t.val) & (s.val > t.val - time[j])
    one_job[t] = gp.Sum(can_start[j, s].where[running], start[j, s]) <= 1

    return gp.Model(
        m,
        "common_due_date",
        equations=[start_once, one_job],
        problem="MIP",
        sense="min",
        objective=gp.Sum(can_start[j, t], cost[j, t] * start[j, t]),
    )


def get_starts(model: gp.Model) -> dict[int, int]:
    """Return the start time of each job, in the order of the schedule."""
    records = model.container["start"].records
    chosen = records[records["level"] > 0.5]
    starts = zip(chosen["j"].astype(int), chosen["t"].astype(int), strict=True)
    return dict(sorted(starts, key=lambda item: item[1]))


def main(name: str = "sch10-1-0.4") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: minimum cost {model.objective_value:.0f}")
    print(f"The due date is {data.due_date}")
    times = data.jobs.set_index("job")["time"]
    for job, begin in get_starts(model).items():
        print(f"Job {job}: from {begin} to {begin + times[job]}")


if __name__ == "__main__":
    main(*sys.argv[1:])
