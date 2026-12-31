"""Multi-mode RCPSP: finish a project early by choosing how and when to do each job."""

import sys

import gamspy as gp

from psplib.multi_mode_rcpsp.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    j = gp.Set(m, "j", records=data.jobs, description="jobs")
    i = gp.Alias(m, "i", alias_with=j)
    k = gp.Set(m, "k", records=data.durations["mode"].unique(), description="modes")
    t = gp.Set(m, "t", records=data.times, description="times")
    s = gp.Alias(m, "s", alias_with=t)
    r = gp.Set(
        m,
        "r",
        records=data.capacity["resource"],
        description="resources that are available again in every period",
    )
    n = gp.Set(
        m,
        "n",
        records=data.budget["resource"],
        description="resources with a budget for the whole project",
    )
    precedes = gp.Set(
        m,
        "precedes",
        domain=[i, j],
        records=data.precedence,
        description="job i must end before job j starts",
    )
    window = gp.Set(
        m,
        "window",
        domain=[j, k, t],
        records=data.windows,
        description="job j can start in mode k at time t",
    )

    # Parameters
    duration = gp.Parameter(
        m,
        "duration",
        domain=[j, k],
        records=data.durations,
        description="periods that job j takes in mode k",
    )
    usage = gp.Parameter(
        m,
        "usage",
        domain=[j, k, r],
        records=data.usage,
        description="amount of resource r that job j uses in every period",
    )
    capacity = gp.Parameter(
        m,
        "capacity",
        domain=r,
        records=data.capacity,
        description="amount of resource r available in every period",
    )
    spending = gp.Parameter(
        m,
        "spending",
        domain=[j, k, n],
        records=data.spending,
        description="amount of resource n that job j uses in total",
    )
    budget = gp.Parameter(
        m,
        "budget",
        domain=n,
        records=data.budget,
        description="amount of resource n available for the whole project",
    )
    time = gp.Parameter(
        m,
        "time",
        domain=t,
        records=[(value, value) for value in data.times],
        description="time t as a number",
    )

    # Variables
    start = gp.Variable(
        m,
        "start",
        type="binary",
        domain=[j, k, t],
        description="1 if job j starts in mode k at time t",
    )

    # Equations
    start_once = gp.Equation(
        m,
        "start_once",
        domain=j,
        description="every job starts exactly once, in one mode",
    )
    start_once[j] = gp.Sum(window[j, k, t], start[j, k, t]) == 1

    wait = gp.Equation(
        m, "wait", domain=[i, j], description="job j starts after job i has ended"
    )
    wait[precedes[i, j]] = gp.Sum(window[j, k, t], time[t] * start[j, k, t]) >= gp.Sum(
        window[i, k, t], (time[t] + duration[i, k]) * start[i, k, t]
    )

    share = gp.Equation(
        m,
        "share",
        domain=[r, t],
        description="the jobs that are running at time t fit within the capacity",
    )
    # A job is running at time t if it started at most duration - 1 periods earlier.
    running = (time[s] <= time[t]) & (time[s] > time[t] - duration[j, k])
    share[r, t] = (
        gp.Sum(window[j, k, s].where[running], usage[j, k, r] * start[j, k, s])
        <= capacity[r]
    )

    spend = gp.Equation(
        m, "spend", domain=n, description="all jobs together fit within the budget"
    )
    spend[n] = gp.Sum(window[j, k, t], spending[j, k, n] * start[j, k, t]) <= budget[n]

    # The last job marks the end of the project and takes no time.
    last = str(data.jobs[-1])
    return gp.Model(
        m,
        "multi_mode_rcpsp",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(window[last, k, t], time[t] * start[last, k, t]),
    )


def get_schedule(model: gp.Model) -> dict[int, tuple[int, int]]:
    """Return the mode and the start time of each job."""
    start = model.container["start"].toDict()
    return {
        int(job): (int(mode), int(time))
        for (job, mode, time), value in start.items()
        if value > 0.5
    }


def main(name: str = "example") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: the project takes {model.objective_value:g} periods")
    for job, (mode, time) in get_schedule(model).items():
        print(f"Job {job} starts at time {time} in mode {mode}")


if __name__ == "__main__":
    main(*sys.argv[1:])
