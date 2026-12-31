"""Job shop: schedule jobs on machines, so that everything is finished early."""

import sys

import gamspy as gp

from or_library.job_shop.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    operations = data.operations
    # Doing one operation after another takes this long, so no good schedule is longer.
    horizon = int(operations["duration"].sum())

    # Sets
    j = gp.Set(m, "j", records=data.jobs, description="jobs")
    j2 = gp.Alias(m, "j2", j)
    k = gp.Set(m, "k", records=data.machines, description="machines")
    k2 = gp.Alias(m, "k2", k)
    pairs = gp.Set(m, "pairs", domain=[j, j2], description="each pair of jobs, once")
    pairs[j, j2] = j.val < j2.val
    steps = operations.assign(next=operations.groupby("job")["machine"].shift(-1))
    route = gp.Set(
        m,
        "route",
        domain=[j, k, k2],
        records=steps.dropna().astype(int)[["job", "machine", "next"]],
        description="job j goes from machine k to machine k2",
    )

    # Parameters
    duration = gp.Parameter(
        m,
        "duration",
        domain=[j, k],
        records=operations[["job", "machine", "duration"]],
        description="time that job j needs on machine k",
    )

    # Variables
    start = gp.Variable(
        m,
        "start",
        type="positive",
        domain=[j, k],
        description="time when job j starts on machine k",
    )
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[j, j2, k],
        description="1 if job j is before job j2 on machine k, 0 if it is after it",
    )
    makespan = gp.Variable(m, "makespan", description="time when all jobs are finished")

    # Equations
    finish = gp.Equation(m, "finish", domain=[j, k])
    finish[j, k] = makespan >= start[j, k] + duration[j, k]
    follow_route = gp.Equation(
        m,
        "follow_route",
        domain=[j, k, k2],
        description="a job is finished on one machine before it starts on the next",
    )
    follow_route[route[j, k, k2]] = start[j, k2] >= start[j, k] + duration[j, k]
    first_before = gp.Equation(
        m,
        "first_before",
        domain=[j, j2, k],
        description="job j2 waits for job j if j is before j2",
    )
    first_before[pairs[j, j2], k] = start[j2, k] >= start[j, k] + duration[
        j, k
    ] - horizon * (1 - before[j, j2, k])
    second_before = gp.Equation(
        m,
        "second_before",
        domain=[j, j2, k],
        description="job j waits for job j2 if j is after j2",
    )
    second_before[pairs[j, j2], k] = (
        start[j, k] >= start[j2, k] + duration[j2, k] - horizon * before[j, j2, k]
    )

    # This constraint isn't needed for a correct solution, but it helps the solver.
    machine_time = gp.Equation(
        m, "machine_time", domain=k, description="machine k needs time for all jobs"
    )
    machine_time[k] = makespan >= gp.Sum(j, duration[j, k])

    return gp.Model(
        m,
        "job_shop",
        equations=[finish, follow_route, first_before, second_before, machine_time],
        problem="MIP",
        sense="min",
        objective=makespan,
    )


def get_schedule(model: gp.Model) -> dict[int, list[tuple[float, int]]]:
    """Return the start time and the job of each operation, for each machine."""
    schedule = {}
    for (job, machine), time in model.container["start"].toDict().items():
        schedule.setdefault(int(machine), []).append((time, int(job)))
    return {machine: sorted(schedule[machine]) for machine in sorted(schedule)}


def main(name: str = "ft06") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: all jobs are finished at {model.objective_value:.0f}")
    for machine, operations in get_schedule(model).items():
        order = ", ".join(f"job {job} at {time:.0f}" for time, job in operations)
        print(f"Machine {machine}: {order}")


if __name__ == "__main__":
    main(*sys.argv[1:])
