"""Crew scheduling: give all tasks to a number of crews at the lowest cost."""

import sys

import gamspy as gp

from or_library.crew_scheduling.data_loader import Data, load


def build_model(data: Data, crews: int) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.tasks["task"], description="tasks")
    j = gp.Alias(m, "j", i)
    can_follow = gp.Set(
        m,
        "can_follow",
        domain=[i, j],
        records=data.transitions[["task", "next"]],
        description="task j can come directly after task i",
    )

    # Parameters
    start = gp.Parameter(
        m,
        "start",
        domain=i,
        records=data.tasks[["task", "start"]],
        description="start time of task i",
    )
    finish = gp.Parameter(
        m,
        "finish",
        domain=i,
        records=data.tasks[["task", "finish"]],
        description="finish time of task i",
    )
    cost = gp.Parameter(
        m,
        "cost",
        domain=[i, j],
        records=data.transitions,
        description="cost of doing task j directly after task i",
    )
    limit = data.time_limit

    # Variables
    follow = gp.Variable(
        m,
        "follow",
        type="binary",
        domain=[i, j],
        description="1 if a crew does task j directly after task i",
    )
    first = gp.Variable(
        m,
        "first",
        type="binary",
        domain=i,
        description="1 if task i is the first task of a crew",
    )
    on_duty = gp.Variable(
        m,
        "on_duty",
        domain=i,
        description="how long the crew has been on duty when it finishes task i",
    )
    on_duty.lo[i] = finish[i] - start[i]
    on_duty.up[i] = limit

    # Equations
    do_task = gp.Equation(
        m, "do_task", domain=j, description="each task is first or follows another one"
    )
    do_task[j] = first[j] + gp.Sum(can_follow[i, j], follow[i, j]) == 1

    one_next = gp.Equation(
        m, "one_next", domain=i, description="at most one task follows task i"
    )
    one_next[i] = gp.Sum(can_follow[i, j], follow[i, j]) <= 1

    use_crews = gp.Equation(m, "use_crews", description="each crew has a first task")
    use_crews[...] = gp.Sum(i, first[i]) == crews

    # If task j doesn't follow task i, the last term makes the constraint redundant.
    count_time = gp.Equation(
        m,
        "count_time",
        domain=[i, j],
        description="time on duty grows from task i to task j",
    )
    count_time[can_follow[i, j]] = on_duty[j] >= on_duty[i] + finish[j] - finish[i] - (
        limit + start[j] - finish[i]
    ) * (1 - follow[i, j])

    # Objective
    total_cost = gp.Sum(can_follow[i, j], cost[i, j] * follow[i, j])

    return gp.Model(
        m,
        "crew_scheduling",
        equations=[do_task, one_next, use_crews, count_time],
        problem="MIP",
        sense="min",
        objective=total_cost,
    )


def get_schedules(model: gp.Model) -> list[list[int]]:
    """Return the tasks of each crew, in order."""
    first = model.container["first"].records
    follow = model.container["follow"].records
    chosen = follow[follow["level"] > 0.5].astype({"i": int, "j": int})
    next_task = dict(zip(chosen["i"], chosen["j"], strict=True))

    schedules = []
    for task in first.loc[first["level"] > 0.5, "i"].astype(int):
        schedule = [task]
        while schedule[-1] in next_task:
            schedule.append(next_task[schedule[-1]])
        schedules.append(schedule)
    return schedules


def main(name: str = "csp50", crews: str = "27") -> None:
    model = build_model(load(name), int(crews))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name} with {crews} crews: total cost {model.objective_value:.0f}")
    for number, tasks in enumerate(get_schedules(model), start=1):
        print(f"Crew {number}:", *tasks)


if __name__ == "__main__":
    main(*sys.argv[1:])
