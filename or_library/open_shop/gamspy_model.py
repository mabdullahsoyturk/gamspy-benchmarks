"""Open shop: schedule jobs on machines in any order, to finish everything early."""

import sys

import gamspy as gp

from or_library.open_shop.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    j = gp.Set(m, "j", records=data.jobs, description="jobs")
    j2 = gp.Alias(m, "j2", j)
    k = gp.Set(m, "k", records=data.machines, description="machines")
    k2 = gp.Alias(m, "k2", k)
    job_pairs = gp.Set(
        m, "job_pairs", domain=[j, j2], description="each pair of jobs, once"
    )
    job_pairs[j, j2] = j.val < j2.val
    machine_pairs = gp.Set(
        m, "machine_pairs", domain=[k, k2], description="each pair of machines, once"
    )
    machine_pairs[k, k2] = k.val < k2.val

    # Parameters
    duration = gp.Parameter(
        m,
        "duration",
        domain=[j, k],
        records=data.durations,
        description="time that job j needs on machine k",
    )
    horizon = data.upper_bound  # a schedule of this length is known

    # Variables
    start = gp.Variable(
        m,
        "start",
        type="positive",
        domain=[j, k],
        description="time when job j starts on machine k",
    )
    job_before = gp.Variable(
        m,
        "job_before",
        type="binary",
        domain=[j, j2, k],
        description="1 if machine k does job j before job j2, 0 if after it",
    )
    machine_before = gp.Variable(
        m,
        "machine_before",
        type="binary",
        domain=[j, k, k2],
        description="1 if job j is on machine k before machine k2, 0 if after it",
    )
    makespan = gp.Variable(m, "makespan", description="time when all jobs are finished")
    makespan.up[...] = horizon

    # Equations
    finish = gp.Equation(m, "finish", domain=[j, k])
    finish[j, k] = makespan >= start[j, k] + duration[j, k]
    first_job = gp.Equation(
        m,
        "first_job",
        domain=[j, j2, k],
        description="job j2 waits for job j if j is before j2 on machine k",
    )
    first_job[job_pairs[j, j2], k] = start[j2, k] >= start[j, k] + duration[
        j, k
    ] - horizon * (1 - job_before[j, j2, k])
    second_job = gp.Equation(
        m,
        "second_job",
        domain=[j, j2, k],
        description="job j waits for job j2 if j is after j2 on machine k",
    )
    second_job[job_pairs[j, j2], k] = (
        start[j, k] >= start[j2, k] + duration[j2, k] - horizon * job_before[j, j2, k]
    )
    first_machine = gp.Equation(
        m,
        "first_machine",
        domain=[j, k, k2],
        description="machine k2 waits for job j if j is on machine k first",
    )
    first_machine[j, machine_pairs[k, k2]] = start[j, k2] >= start[j, k] + duration[
        j, k
    ] - horizon * (1 - machine_before[j, k, k2])
    second_machine = gp.Equation(
        m,
        "second_machine",
        domain=[j, k, k2],
        description="machine k waits for job j if j is on machine k2 first",
    )
    second_machine[j, machine_pairs[k, k2]] = (
        start[j, k]
        >= start[j, k2] + duration[j, k2] - horizon * machine_before[j, k, k2]
    )

    # These two constraints aren't needed for a correct solution, but they help the
    # solver.
    machine_time = gp.Equation(
        m, "machine_time", domain=k, description="machine k needs time for all jobs"
    )
    machine_time[k] = makespan >= gp.Sum(j, duration[j, k])
    job_time = gp.Equation(
        m, "job_time", domain=j, description="job j needs time on all machines"
    )
    job_time[j] = makespan >= gp.Sum(k, duration[j, k])

    return gp.Model(
        m,
        "open_shop",
        equations=[
            finish,
            first_job,
            second_job,
            first_machine,
            second_machine,
            machine_time,
            job_time,
        ],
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


def main(name: str = "openshop-4x4-1") -> None:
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
