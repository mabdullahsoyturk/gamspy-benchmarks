"""Shift minimization: do all tasks with as few workers as possible."""

import sys

import gamspy as gp

from or_library.shift_minimization.data_loader import Data, load


def find_groups(data: Data) -> list[set[int]]:
    """Return the groups of tasks that are all running at the same time.

    A group that is part of a larger one is left out.
    """
    tasks = data.tasks
    groups = []
    for start in sorted(set(tasks["start"])):
        # A task that ends at this moment isn't running anymore.
        running = tasks[(tasks["start"] <= start) & (tasks["end"] > start)]
        groups.append(set(running["task"]))
    # Between two starts, tasks only end. So a group can only be part of the next one.
    return [
        group
        for group, following in zip(groups, [*groups[1:], set()], strict=True)
        if not group <= following
    ]


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    groups = find_groups(data)

    # Sets
    w = gp.Set(m, "w", records=data.workers, description="workers")
    t = gp.Set(m, "t", records=data.tasks["task"], description="tasks")
    g = gp.Set(
        m,
        "g",
        records=range(1, len(groups) + 1),
        description="groups of tasks that are running at the same time",
    )
    can_do = gp.Set(
        m,
        "can_do",
        domain=[w, t],
        records=data.can_do,
        description="worker w can do task t",
    )
    in_group = gp.Set(
        m,
        "in_group",
        domain=[g, t],
        records=[
            (number, task)
            for number, group in enumerate(groups, start=1)
            for task in sorted(group)
        ],
        description="task t is in group g",
    )

    # Variables
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[w, t],
        description="1 if worker w does task t",
    )
    use = gp.Variable(
        m, "use", type="binary", domain=w, description="1 if worker w does any task"
    )

    # Equations
    do_task = gp.Equation(m, "do_task", domain=t)
    do_task[t] = gp.Sum(can_do[w, t], assign[w, t]) == 1
    one_at_a_time = gp.Equation(
        m,
        "one_at_a_time",
        domain=[w, g],
        description="a worker does at most one task of a group, and none if not used",
    )
    one_at_a_time[w, g] = (
        gp.Sum(in_group[g, t].where[can_do[w, t]], assign[w, t]) <= use[w]
    )

    return gp.Model(
        m,
        "shift_minimization",
        equations=[do_task, one_at_a_time],
        problem="MIP",
        sense="min",
        objective=gp.Sum(w, use[w]),
    )


def get_assignment(model: gp.Model) -> dict[int, int]:
    """Return the worker of each task."""
    records = model.container["assign"].records
    chosen = records[records["level"] > 0.5]
    pairs = zip(chosen["t"].astype(int), chosen["w"].astype(int), strict=True)
    return dict(sorted(pairs))


def main(name: str = "data_1_23_40_66") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: {model.objective_value:.0f} workers")
    assignment = get_assignment(model)
    for worker in sorted(set(assignment.values())):
        tasks = [str(task) for task, chosen in assignment.items() if chosen == worker]
        print(f"Worker {worker}: tasks {', '.join(tasks)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
