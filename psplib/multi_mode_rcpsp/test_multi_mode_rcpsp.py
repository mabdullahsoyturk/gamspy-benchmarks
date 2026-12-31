from itertools import product

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.psplib import Project
from common.reference import Proven, Published
from psplib.multi_mode_rcpsp.data_loader import load, prepare, read_project
from psplib.multi_mode_rcpsp.gamspy_model import build_model, get_schedule
from psplib.single_mode_rcpsp import test_single_mode_rcpsp as single_mode

OPTIMAL = "PSPLIB, optimal solutions by A. Sprecher and A. Drexl"
IMPOSSIBLE = (
    gp.ModelStatus.IntegerInfeasible,
    gp.ModelStatus.InfeasibleGlobal,
    gp.ModelStatus.InfeasibleNoSolution,
)


def to_dict(table: pd.DataFrame) -> dict:
    """Return the last column by the other ones."""
    return {tuple(row[:-1]): row[-1] for row in table.itertuples(index=False)}


def works(project: Project, schedule: dict[int, tuple[int, int]]) -> bool:
    """Check a mode and a start time for each job, with the data of the project only."""
    duration, amounts = to_dict(project.modes), to_dict(project.usage)
    end = {job: time + duration[job, mode] for job, (mode, time) in schedule.items()}
    if any(
        end[job] > schedule[successor][1]
        for job, successor in project.precedence.itertuples(index=False)
    ):
        return False
    for resource, capacity in project.capacity.itertuples(index=False):
        if resource in project.nonrenewable:
            groups = [list(schedule)]
        else:
            groups = [
                [job for job in schedule if schedule[job][1] <= period < end[job]]
                for period in range(max(end.values()))
            ]
        for jobs in groups:
            used = sum(amounts.get((j, schedule[j][0], resource), 0) for j in jobs)
            if used > capacity:
                return False
    return True


def find_shortest(project: Project) -> int | None:
    """Return the length of the shortest project, without the model: try everything."""
    duration = to_dict(project.modes)
    first, *jobs, last = project.jobs
    shortest = None
    for modes in product([1, 2], repeat=len(jobs)):
        for times in product(range(project.horizon + 1), repeat=len(jobs)):
            ends = [
                time + duration[job, mode]
                for job, mode, time in zip(jobs, modes, times, strict=True)
            ]
            if shortest is not None and max(ends) >= shortest:
                continue
            schedule = dict(zip(jobs, zip(modes, times, strict=True), strict=True))
            schedule |= {first: (1, 0), last: (1, max(ends))}
            if works(project, schedule):
                shortest = max(ends)
    return shortest


def make_random(seed: int) -> Project:
    """Return a project with three jobs between the start and the end."""
    random = np.random.default_rng(seed)
    modes = [(1, 1, 0), (5, 1, 0)]
    usage = []
    for job in (2, 3, 4):
        fast, slow = sorted(random.integers(1, 5, 2))
        modes += [(job, 1, int(fast)), (job, 2, int(slow))]
        for mode in (1, 2):
            # The fast mode often needs more.
            low = 3 if mode == 1 else 1
            usage.append((job, mode, "R1", int(random.integers(low, low + 4))))
            usage.append((job, mode, "N1", int(random.integers(low, low + 4))))
    precedence = [(1, 2), (1, 3), (1, 4), (2, 5), (3, 5), (4, 5)]
    if random.random() < 0.7:
        precedence.append((2, int(random.integers(3, 5))))
    modes.sort()
    return Project(
        jobs=[1, 2, 3, 4, 5],
        horizon=sum(max(d for j, _, d in modes if j == job) for job in range(1, 6)),
        precedence=pd.DataFrame(sorted(precedence), columns=["job", "successor"]),
        modes=pd.DataFrame(modes, columns=["job", "mode", "duration"]),
        usage=pd.DataFrame(usage, columns=["job", "mode", "resource", "amount"]),
        capacity=pd.DataFrame(
            [("R1", int(random.integers(4, 8))), ("N1", int(random.integers(6, 13)))],
            columns=["resource", "capacity"],
        ),
    )


def solve(model: gp.Model) -> float | None:
    """Return the length of the project, or None if there is no schedule."""
    model.solve(options=gp.Options(relative_optimality_gap=0))
    if model.status in IMPOSSIBLE:
        return None
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def find_shortest_by_order(project: Project) -> float:
    """Return the length of the shortest project, without the model.

    This tries all modes that are within the budgets, and all orders of the jobs.
    """
    in_budget = project.usage["resource"].isin(project.nonrenewable)
    usage, spending = project.usage[~in_budget], project.usage[in_budget]
    limits = dict(project.capacity.itertuples(index=False, name=None))
    options = project.modes.groupby("job")["mode"].apply(list)
    shortest = np.inf
    for modes in product(*options):
        chosen = pd.DataFrame({"job": options.index, "mode": modes})
        spent = spending.merge(chosen).groupby("resource")["amount"].sum()
        needs = usage.merge(chosen)
        most = needs.groupby("resource")["amount"].max()
        if any(
            amount > limits[name] for name, amount in [*spent.items(), *most.items()]
        ):
            continue
        length = single_mode.find_shortest(
            project.modes.merge(chosen)[["job", "duration"]],
            project.precedence,
            needs[["job", "resource", "amount"]],
            project.capacity,
        )
        shortest = min(shortest, length)
    return shortest


def test_example():
    project = read_project("example")
    model = build_model(prepare(project))
    reference = Proven(9, "our own solve", integer=True)
    assert reference.matches(solve(model))
    schedule = get_schedule(model)
    assert works(project, schedule)
    assert schedule[project.jobs[-1]][1] == 9
    assert find_shortest_by_order(project) == 9


def test_loader():
    data = load("example")
    assert data.jobs == list(range(1, 9))
    assert data.capacity["resource"].tolist() == ["R1", "R2"]
    assert data.budget["resource"].tolist() == ["N1", "N2"]
    assert set(data.usage["resource"]) == {"R1", "R2"}
    assert set(data.spending["resource"]) == {"N1", "N2"}


# Together, these problems catch a model without any one of its rules. The second one
# has no schedule.
@pytest.mark.parametrize("seed", [1, 2, 3, 16, 21])
def test_random_projects(seed):
    project = make_random(seed)
    shortest = find_shortest(project)
    model = build_model(prepare(project))
    assert solve(model) == shortest
    if shortest is not None:
        schedule = get_schedule(model)
        assert works(project, schedule)
        assert schedule[5][1] == shortest


@pytest.mark.parametrize(
    ("name", "length"),
    [
        pytest.param("j1010_1", 17, marks=pytest.mark.download),
        pytest.param("j1037_3", 29, marks=pytest.mark.download),
        pytest.param("j2010_1", 18, marks=pytest.mark.download),
        pytest.param("m510_1", 15, marks=pytest.mark.download),
        # The search for modes within the budgets finds nothing for this one.
        pytest.param(
            "j1042_10", 12, marks=[pytest.mark.download, pytest.mark.full_license]
        ),
    ],
)
def test_published(name, length):
    model = build_model(load(name))
    assert Published(length, OPTIMAL, integer=True).matches(solve(model))


@pytest.mark.download
@pytest.mark.full_license
def test_impossible_project():
    # PSPLIB's list of solutions doesn't have this project.
    assert solve(build_model(load("j301_1"))) is None
