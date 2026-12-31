"""Generalized assignment: give jobs to agents who each have a limited capacity."""

import sys

import gamspy as gp

from or_library.generalized_assignment.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.capacity["agent"], description="agents")
    j = gp.Set(m, "j", records=data.jobs, description="jobs")

    # Parameters
    value = gp.Parameter(
        m,
        "value",
        domain=[i, j],
        records=data.values,
        description="profit or cost of giving job j to agent i",
    )
    usage = gp.Parameter(
        m,
        "usage",
        domain=[i, j],
        records=data.usage,
        description="capacity that agent i needs for job j",
    )
    capacity = gp.Parameter(
        m,
        "capacity",
        domain=i,
        records=data.capacity,
        description="capacity of agent i",
    )

    # Variables
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[i, j],
        description="1 if job j is given to agent i",
    )

    # Equations
    assign_job = gp.Equation(
        m, "assign_job", domain=j, description="every job is given to one agent"
    )
    assign_job[j] = gp.Sum(i, assign[i, j]) == 1

    respect_capacity = gp.Equation(
        m,
        "respect_capacity",
        domain=i,
        description="the jobs of agent i fit within the capacity",
    )
    respect_capacity[i] = gp.Sum(j, usage[i, j] * assign[i, j]) <= capacity[i]

    return gp.Model(
        m,
        "generalized_assignment",
        equations=[assign_job, respect_capacity],
        problem="MIP",
        sense="max" if data.maximize else "min",
        objective=gp.Sum([i, j], value[i, j] * assign[i, j]),
    )


def get_assignment(model: gp.Model) -> dict[int, int]:
    """Return the agent of each job."""
    assign = model.container["assign"].records
    chosen = assign[assign["level"] > 0.5]
    return dict(zip(chosen["j"].astype(int), chosen["i"].astype(int), strict=True))


def main(name: str = "gap1-1") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    kind = "profit" if data.maximize else "cost"
    print(f"{name}: total {kind} {model.objective_value:g}")
    for job, agent in sorted(get_assignment(model).items()):
        print(f"Job {job} is given to agent {agent}")


if __name__ == "__main__":
    main(*sys.argv[1:])
