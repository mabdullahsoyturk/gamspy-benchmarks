"""Single-mode RCPSP: finish a project early, although its jobs share resources."""

import sys

import gamspy as gp

from psplib.single_mode_rcpsp.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    j = gp.Set(m, "j", records=data.jobs, description="jobs")
    i = gp.Alias(m, "i", alias_with=j)
    t = gp.Set(m, "t", records=data.times, description="times")
    s = gp.Alias(m, "s", alias_with=t)
    r = gp.Set(m, "r", records=data.capacity["resource"], description="resources")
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
        domain=[j, t],
        records=data.windows,
        description="job j can start at time t",
    )

    # Parameters
    duration = gp.Parameter(
        m,
        "duration",
        domain=j,
        records=data.durations,
        description="periods job j takes",
    )
    usage = gp.Parameter(
        m,
        "usage",
        domain=[j, r],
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
        domain=[j, t],
        description="1 if job j starts at time t",
    )

    # Equations
    start_once = gp.Equation(
        m, "start_once", domain=j, description="every job starts exactly once"
    )
    start_once[j] = gp.Sum(window[j, t], start[j, t]) == 1

    wait = gp.Equation(
        m, "wait", domain=[i, j], description="job j starts after job i has ended"
    )
    wait[precedes[i, j]] = (
        gp.Sum(window[j, t], time[t] * start[j, t])
        >= gp.Sum(window[i, t], time[t] * start[i, t]) + duration[i]
    )

    share = gp.Equation(
        m,
        "share",
        domain=[r, t],
        description="the jobs that are running at time t fit within the capacity",
    )
    # A job is running at time t if it started at most duration - 1 periods earlier.
    running = (time[s] <= time[t]) & (time[s] > time[t] - duration[j])
    share[r, t] = (
        gp.Sum(window[j, s].where[running], usage[j, r] * start[j, s]) <= capacity[r]
    )

    # The last job marks the end of the project and takes no time.
    last = str(data.jobs[-1])
    return gp.Model(
        m,
        "single_mode_rcpsp",
        equations=[start_once, wait, share],
        problem="MIP",
        sense="min",
        objective=gp.Sum(window[last, t], time[t] * start[last, t]),
    )


def get_start_times(model: gp.Model) -> dict[int, int]:
    """Return the start time of each job."""
    start = model.container["start"].records
    chosen = start[start["level"] > 0.5]
    return dict(zip(chosen["j"].astype(int), chosen["t"].astype(int), strict=True))


def main(name: str = "example") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: the project takes {model.objective_value:g} periods")
    for job, time in get_start_times(model).items():
        print(f"Job {job} starts at time {time}")


if __name__ == "__main__":
    main(*sys.argv[1:])
