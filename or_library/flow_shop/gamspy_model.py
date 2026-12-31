"""Flow shop: find the order of jobs that finishes everything early."""

import sys

import gamspy as gp

from or_library.flow_shop.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    p = gp.Set(m, "p", records=data.jobs, description="positions in the order of jobs")
    j = gp.Set(m, "j", records=data.jobs, description="jobs")
    k = gp.Set(m, "k", records=data.machines, description="machines, in order")

    # Parameters
    duration = gp.Parameter(
        m,
        "duration",
        domain=[j, k],
        records=data.durations,
        description="time that job j needs on machine k",
    )

    # Variables
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[j, p],
        description="1 if job j has position p in the order",
    )
    end = gp.Variable(
        m,
        "end",
        type="positive",
        domain=[p, k],
        description="time when the job at position p is finished on machine k",
    )
    makespan = gp.Variable(m, "makespan", description="time when all jobs are finished")

    # Equations
    one_position = gp.Equation(m, "one_position", domain=j)
    one_position[j] = gp.Sum(p, assign[j, p]) == 1
    one_job = gp.Equation(m, "one_job", domain=p)
    one_job[p] = gp.Sum(j, assign[j, p]) == 1

    # p - 1 is the position before p, and k - 1 the machine before k. For the first
    # position and the first machine, these terms are 0.
    time_needed = gp.Sum(j, duration[j, k] * assign[j, p])
    after_previous_job = gp.Equation(
        m,
        "after_previous_job",
        domain=[p, k],
        description="a machine finishes the job before p, then the job at p",
    )
    after_previous_job[p, k] = end[p, k] >= end[p - 1, k] + time_needed
    after_previous_machine = gp.Equation(
        m,
        "after_previous_machine",
        domain=[p, k],
        description="a job is finished on machine k - 1, then on machine k",
    )
    after_previous_machine[p, k] = end[p, k] >= end[p, k - 1] + time_needed
    finish = gp.Equation(m, "finish", domain=[p, k])
    finish[p, k] = makespan >= end[p, k]

    return gp.Model(
        m,
        "flow_shop",
        equations=[
            one_position,
            one_job,
            after_previous_job,
            after_previous_machine,
            finish,
        ],
        problem="MIP",
        sense="min",
        objective=makespan,
    )


def get_order(model: gp.Model) -> list[int]:
    """Return the jobs in the order in which the machines do them."""
    assign = model.container["assign"].toDict()
    chosen = [(int(p), int(j)) for (j, p), level in assign.items() if level > 0.5]
    return [job for _, job in sorted(chosen)]


def main(name: str = "car1") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: all jobs are finished at {model.objective_value:.0f}")
    print(f"Order of jobs: {', '.join(map(str, get_order(model)))}")


if __name__ == "__main__":
    main(*sys.argv[1:])
