"""Hybrid reentrant shop: assign jobs to two machines that share a server."""

import sys

import gamspy as gp

from or_library.hybrid_reentrant_shop.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    step = data.initialization

    # Sets
    j = gp.Set(m, "j", records=data.jobs["job"], description="jobs, in order")

    # Parameters
    setup = gp.Parameter(
        m,
        "setup",
        domain=j,
        records=data.jobs[["job", "setup"]],
        description="time that job j needs on the server",
    )
    processing = gp.Parameter(
        m,
        "processing",
        domain=j,
        records=data.jobs[["job", "processing"]],
        description="time of the last step of job j",
    )
    # Doing one job after the other takes this long. No good schedule is longer.
    horizon = int((step + data.jobs["setup"] + data.jobs["processing"]).sum())

    # Variables
    new_batch = gp.Variable(
        m,
        "new_batch",
        type="binary",
        domain=j,
        description="1 if job j starts a batch, on the other machine than job j-1",
    )
    new_batch.fx[j].where[j.val == 1] = 1
    init_end = gp.Variable(
        m,
        "init_end",
        type="positive",
        domain=j,
        description="time when job j is initialized",
    )
    batch_ready = gp.Variable(
        m,
        "batch_ready",
        type="positive",
        domain=j,
        description="time when job j and all later jobs of its batch are initialized",
    )
    setup_end = gp.Variable(
        m,
        "setup_end",
        type="positive",
        domain=j,
        description="time when the server has finished job j",
    )
    end = gp.Variable(
        m,
        "end",
        type="positive",
        domain=j,
        description="time when job j is finished",
    )
    other_free = gp.Variable(
        m,
        "other_free",
        type="positive",
        domain=j,
        description="time when the machine that doesn't do job j is free",
    )
    makespan = gp.Variable(m, "makespan", description="time when all jobs are finished")

    # Equations. For the first job, terms with j - 1 are 0. For the last job, terms with
    # j + 1 are 0.
    init_order = gp.Equation(
        m, "init_order", domain=j, description="jobs are initialized in order"
    )
    init_order[j] = init_end[j] >= init_end[j - 1] + step
    init_new_batch = gp.Equation(
        m,
        "init_new_batch",
        domain=j,
        description="a new batch waits until its machine is free",
    )
    init_new_batch[j] = init_end[j] >= other_free[j - 1] + step - horizon * (
        1 - new_batch[j]
    )

    setup_after_init = gp.Equation(m, "setup_after_init", domain=j)
    setup_after_init[j] = setup_end[j] >= init_end[j] + setup[j]
    setup_order = gp.Equation(
        m, "setup_order", domain=j, description="the server does the jobs in order"
    )
    setup_order[j] = setup_end[j] >= setup_end[j - 1] + setup[j]

    ready_after_init = gp.Equation(m, "ready_after_init", domain=j)
    ready_after_init[j] = batch_ready[j] >= init_end[j]
    ready_after_next = gp.Equation(
        m,
        "ready_after_next",
        domain=j,
        description="a batch also waits for the next job, if that is in the batch",
    )
    ready_after_next[j] = (
        batch_ready[j] >= batch_ready[j + 1] - horizon * new_batch[j + 1]
    )

    end_after_setup = gp.Equation(m, "end_after_setup", domain=j)
    end_after_setup[j] = end[j] >= setup_end[j] + processing[j]
    end_after_ready = gp.Equation(m, "end_after_ready", domain=j)
    end_after_ready[j] = end[j] >= batch_ready[j] + processing[j]
    end_order = gp.Equation(
        m,
        "end_order",
        domain=j,
        description="a machine does the jobs of a batch in order",
    )
    end_order[j] = end[j] >= end[j - 1] + processing[j] - horizon * new_batch[j]

    same_other = gp.Equation(
        m,
        "same_other",
        domain=j,
        description="in a batch, the other machine stays the same",
    )
    same_other[j] = other_free[j] >= other_free[j - 1] - horizon * new_batch[j]
    new_other = gp.Equation(
        m,
        "new_other",
        domain=j,
        description="for a new batch, the other machine is the one that did job j-1",
    )
    new_other[j] = other_free[j] >= end[j - 1] - horizon * (1 - new_batch[j])

    finish = gp.Equation(m, "finish", domain=j)
    finish[j] = makespan >= end[j]
    # This constraint follows from the others, but it helps the solver.
    share_work = gp.Equation(
        m, "share_work", description="two machines share the work of all jobs"
    )
    share_work[...] = 2 * makespan >= gp.Sum(j, step + processing[j])

    return gp.Model(
        m,
        "hybrid_reentrant_shop",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=makespan,
    )


def get_batches(model: gp.Model) -> list[list[int]]:
    """Return the jobs of each batch, in order."""
    batches = []
    for job, level in model.container["new_batch"].toList():
        if level > 0.5:
            batches.append([])
        batches[-1].append(int(job))
    return batches


def main(name: str = "hrs-10_1-1") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: all jobs are finished at {model.objective_value:.0f}")
    for number, batch in enumerate(get_batches(model)):
        jobs = ", ".join(map(str, batch))
        print(f"Machine {'AB'[number % 2]}: {jobs}")


if __name__ == "__main__":
    main(*sys.argv[1:])
