"""Weighted tardiness: order jobs on one machine so that little is finished late."""

import sys

import gamspy as gp
import pandas as pd

from or_library.weighted_tardiness.data_loader import load


def build_model(data: pd.DataFrame) -> gp.Model:
    m = gp.Container()
    total_time = int(data["time"].sum())

    # Sets
    i = gp.Set(m, "i", records=data["job"], description="jobs")
    j = gp.Alias(m, "j", i)
    pairs = gp.Set(m, "pairs", domain=[i, j], description="each pair of jobs, once")
    pairs[i, j] = i.val < j.val

    # Parameters
    time = gp.Parameter(
        m,
        "time",
        domain=i,
        records=data[["job", "time"]],
        description="time that job i takes",
    )
    weight = gp.Parameter(
        m,
        "weight",
        domain=i,
        records=data[["job", "weight"]],
        description="cost for each unit of time that job i is late",
    )
    due = gp.Parameter(
        m,
        "due",
        domain=i,
        records=data[["job", "due"]],
        description="due date of job i",
    )

    # Variables
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[i, j],
        description="1 if job i is done before job j, 0 if j is done before i",
    )
    end = gp.Variable(
        m,
        "end",
        type="positive",
        domain=i,
        description="time when job i is finished",
    )
    late = gp.Variable(
        m,
        "late",
        type="positive",
        domain=i,
        description="how late job i is finished",
    )

    # If job i is at least as short, important and urgent as job j, there is an optimal
    # order with i before j. Fixing these variables makes the problem much smaller.
    i_first = (time[i] <= time[j]) & (weight[i] >= weight[j]) & (due[i] <= due[j])
    j_first = (time[j] <= time[i]) & (weight[j] >= weight[i]) & (due[j] <= due[i])
    # If two jobs are the same, both conditions hold. Then the second line decides.
    before.fx[pairs[i, j]].where[j_first] = 0
    before.fx[pairs[i, j]].where[i_first] = 1

    # Equations
    find_end = gp.Equation(
        m,
        "find_end",
        domain=j,
        description="job j is finished after all jobs before it, and its own time",
    )
    find_end[j] = end[j] == time[j] + gp.Sum(
        pairs[i, j], time[i] * before[i, j]
    ) + gp.Sum(pairs[j, i], time[i] * (1 - before[j, i]))
    first_before = gp.Equation(
        m,
        "first_before",
        domain=[i, j],
        description="job j is finished after job i, if i is before j",
    )
    first_before[pairs[i, j]] = end[j] >= end[i] + time[j] - total_time * (
        1 - before[i, j]
    )
    second_before = gp.Equation(
        m,
        "second_before",
        domain=[i, j],
        description="job i is finished after job j, if j is before i",
    )
    second_before[pairs[i, j]] = end[i] >= end[j] + time[i] - total_time * before[i, j]
    find_late = gp.Equation(m, "find_late", domain=i)
    find_late[i] = late[i] >= end[i] - due[i]

    return gp.Model(
        m,
        "weighted_tardiness",
        equations=[find_end, first_before, second_before, find_late],
        problem="MIP",
        sense="min",
        objective=gp.Sum(i, weight[i] * late[i]),
    )


def get_order(model: gp.Model) -> list[int]:
    """Return the jobs in the order in which they are done."""
    end = model.container["end"].toDict()
    return [int(job) for job in sorted(end, key=end.get)]


def main(name: str = "wt40-28") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total weighted tardiness {model.objective_value:.0f}")
    print("Order:", ", ".join(map(str, get_order(model))))


if __name__ == "__main__":
    main(*sys.argv[1:])
