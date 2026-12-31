"""Resource investment: finish a project on time with the cheapest resources."""

import sys

import gamspy as gp

from psplib.resource_investment.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    j = gp.Set(m, "j", records=data.jobs, description="jobs")
    i = gp.Alias(m, "i", alias_with=j)
    times = range(data.deadline + 1)
    t = gp.Set(m, "t", records=times, description="times")
    s = gp.Alias(m, "s", alias_with=t)
    r = gp.Set(m, "r", records=data.costs["resource"], description="resources")
    linked = gp.Set(
        m,
        "linked",
        domain=[i, j],
        records=data.lags[["from", "to"]],
        description="there is a time lag from job i to job j",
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
    lag = gp.Parameter(
        m,
        "lag",
        domain=[i, j],
        records=data.lags,
        description="job j starts at least this many periods after job i starts",
    )
    usage = gp.Parameter(
        m,
        "usage",
        domain=[j, r],
        records=data.usage,
        description="amount of resource r that job j uses in every period",
    )
    cost = gp.Parameter(
        m,
        "cost",
        domain=r,
        records=data.costs,
        description="cost of one unit of resource r",
    )
    time = gp.Parameter(
        m,
        "time",
        domain=t,
        records=[(value, value) for value in times],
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
    capacity = gp.Variable(
        m,
        "capacity",
        type="positive",
        domain=r,
        description="amount of resource r to buy",
    )

    # Equations
    start_once = gp.Equation(
        m, "start_once", domain=j, description="every job starts exactly once"
    )
    start_once[j] = gp.Sum(window[j, t], start[j, t]) == 1

    wait = gp.Equation(
        m, "wait", domain=[i, j], description="keep the time lag from job i to job j"
    )
    wait[linked[i, j]] = (
        gp.Sum(window[j, t], time[t] * start[j, t])
        >= gp.Sum(window[i, t], time[t] * start[i, t]) + lag[i, j]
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

    return gp.Model(
        m,
        "resource_investment",
        equations=[start_once, wait, share],
        problem="MIP",
        sense="min",
        objective=gp.Sum(r, cost[r] * capacity[r]),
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

    print(f"{name}: the resources cost {model.objective_value:g}")
    capacity = model.container["capacity"].records
    for resource, amount in zip(capacity["r"], capacity["level"], strict=True):
        print(f"Buy {amount:g} of {resource}")
    for job, time in get_start_times(model).items():
        print(f"Job {job} starts at time {time}")


if __name__ == "__main__":
    main(*sys.argv[1:])
