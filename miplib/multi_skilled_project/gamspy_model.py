"""Schedule tasks and choose workers with the right skills for them."""

import sys

import gamspy as gp

from miplib.multi_skilled_project.data_loader import Data, load


def get_earliest_starts(data: Data) -> dict[str, float]:
    """Return when each task can start if there are enough workers."""
    starts = dict.fromkeys(data.duration.index, 0.0)
    for _ in starts:
        for first, second in data.order:
            end = starts[first] + data.duration[first]
            starts[second] = max(starts[second], float(end))
    return starts


def get_related(data: Data) -> set[tuple[str, str]]:
    """Return all pairs in which the second task must be after the first one."""
    related = set(data.order)
    while (
        new := {
            (one, three)
            for one, two in related
            for start, three in data.order
            if start == two
        }
        - related
    ):
        related |= new
    return related


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    # All tasks one after the other end at this time.
    horizon = float(data.duration.sum())

    # Sets
    i = gp.Set(m, "i", records=data.duration.index, description="tasks")
    j = gp.Alias(m, "j", alias_with=i)
    w = gp.Set(m, "w", records=list(data.skills), description="workers")
    s = gp.Set(m, "s", records=data.need.columns, description="skills")
    knows = gp.Set(
        m,
        "knows",
        domain=[w, s],
        records=[(worker, k) for worker, known in data.skills.items() for k in known],
        description="the worker has the skill",
    )
    order = gp.Set(
        m, "order", domain=[i, j], records=data.order, description="task j is later"
    )
    related = gp.Set(
        m,
        "related",
        domain=[i, j],
        records=sorted(get_related(data)),
        description="task j is later, maybe with other tasks between them",
    )

    # Parameters
    duration = gp.Parameter(
        m, "duration", domain=i, records=data.duration, description="duration"
    )
    earliest = gp.Parameter(
        m,
        "earliest",
        domain=i,
        records=list(get_earliest_starts(data).items()),
        description="earliest start of the task",
    )
    need = gp.Parameter(
        m,
        "need",
        domain=[i, s],
        records=data.need.to_numpy(),
        description="workers with this skill that the task needs",
    )
    have = gp.Parameter(m, "have", domain=s, description="workers with this skill")
    have[s] = gp.Sum(knows[w, s], 1)
    useful = gp.Set(
        m,
        "useful",
        domain=[w, i],
        description="the worker has a skill that the task needs",
    )
    useful[w, i] = gp.Sum(knows[w, s].where[need[i, s] > 0], 1) > 0
    any_order = gp.Set(
        m, "any_order", domain=[i, j], description="two tasks that can be in any order"
    )
    any_order[i, j] = (gp.Ord(i) != gp.Ord(j)) & ~related[i, j] & ~related[j, i]
    conflict = gp.Set(
        m,
        "conflict",
        domain=[i, j],
        description="there are not enough workers for both tasks at the same time",
    )
    conflict[any_order[i, j]] = (
        gp.Sum(s.where[need[i, s] + need[j, s] > have[s]], 1) > 0
    )

    # Variables
    start = gp.Variable(
        m, "start", type="positive", domain=i, description="start of the task"
    )
    start.lo[i] = earliest[i]
    work = gp.Variable(
        m,
        "work",
        type="binary",
        domain=[w, i],
        description="1 if the worker is in the task",
    )
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[i, j],
        description="1 if task i ends before task j starts",
    )
    makespan = gp.Variable(
        m, "makespan", type="positive", description="end of the last task"
    )
    makespan.up = horizon

    # Equations
    last = gp.Equation(m, "last", domain=i, description="end of the task")
    last[i] = start[i] + duration[i] <= makespan
    later = gp.Equation(m, "later", domain=[i, j], description="given order")
    later[order[i, j]] = start[i] + duration[i] <= start[j]
    enough = gp.Equation(m, "enough", domain=[i, s], description="workers with a skill")
    enough[i, s].where[need[i, s] > 0] = (
        gp.Sum(knows[w, s], work[w, i].where[useful[w, i]]) >= need[i, s]
    )
    meaning = gp.Equation(m, "meaning", domain=[i, j], description="meaning of before")
    meaning[any_order[i, j]] = start[i] + duration[i] <= start[j] + horizon * (
        1 - before[i, j]
    )
    one_order = gp.Equation(
        m, "one_order", domain=[i, j], description="at most one task is first"
    )
    one_order[any_order[i, j]].where[gp.Ord(i) < gp.Ord(j)] = (
        before[i, j] + before[j, i] <= 1
    )
    busy = gp.Equation(
        m, "busy", domain=[w, i, j], description="one task at a time for a worker"
    )
    busy[w, i, j].where[
        any_order[i, j] & (gp.Ord(i) < gp.Ord(j)) & useful[w, i] & useful[w, j]
    ] = work[w, i] + work[w, j] <= 1 + before[i, j] + before[j, i]
    # This follows from the other constraints, but it gives a much better lower bound.
    whole = gp.Equation(m, "whole", domain=w, description="total time of a worker")
    whole[w] = gp.Sum(useful[w, i], duration[i] * work[w, i]) <= makespan
    apart = gp.Equation(
        m, "apart", domain=[i, j], description="tasks that can't be at the same time"
    )
    apart[conflict[i, j]].where[gp.Ord(i) < gp.Ord(j)] = (
        before[i, j] + before[j, i] >= 1
    )

    return gp.Model(
        m,
        "multi_skilled_project",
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


def get_workers(model: gp.Model) -> dict[str, list[str]]:
    """Return the workers of each task."""
    workers = {task: [] for task in model.container["i"].toList()}
    for (worker, task), value in model.container["work"].toDict().items():
        if value > 0.5:
            workers[task].append(worker)
    return workers


def main(name: str = "medium_02") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Makespan: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    start = model.container["start"].toDict()
    for task, workers in get_workers(model).items():
        end = start[task] + data.duration[task]
        print(f"{task}: {start[task]:.0f} to {end:.0f}, {', '.join(workers)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
