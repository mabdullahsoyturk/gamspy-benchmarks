from itertools import product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from or_library.shift_minimization.data_loader import Data, load, parse
from or_library.shift_minimization.gamspy_model import (
    build_model,
    find_groups,
    get_assignment,
)

SMET = "https://people.cs.kuleuven.be/~pieter.smet/smptsp.html, CMH+LBIH"


def is_valid(data: Data, assignment: dict[int, int]) -> bool:
    """Check without GAMSPy whether each worker can do their tasks."""
    can_do = set(data.can_do.itertuples(index=False, name=None))
    if any((worker, task) not in can_do for task, worker in assignment.items()):
        return False
    free = dict.fromkeys(data.workers, 0)
    for task, start, end in data.tasks.sort_values("start").itertuples(index=False):
        worker = assignment[task]
        if start < free[worker]:
            return False
        free[worker] = end
    return True


def solve(data: Data) -> gp.Model:
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def make_data(tasks: list, can_do: dict[int, list[int]]) -> Data:
    return Data(
        pd.DataFrame(tasks, columns=["task", "start", "end"]),
        list(can_do),
        pd.DataFrame(
            [(worker, task) for worker, tasks in can_do.items() for task in tasks],
            columns=["worker", "task"],
        ),
    )


def test_parser():
    data = load("data_1_23_40_66")
    assert (len(data.workers), len(data.tasks)) == (23, 40)
    assert data.tasks.iloc[0].tolist() == [1, 43, 516]
    first_worker = data.can_do.query("worker == 1")["task"].tolist()
    assert len(first_worker) == 26
    assert first_worker[:4] == [7, 14, 1, 2]  # 6, 13, 0 and 1 in the file


@pytest.mark.parametrize(
    "text",
    [
        "Type = 2\nJobs = 1\n0 5\nQualifications = 1\n1: 0\n",
        "Type = 1\nJobs = 1\n0 5\nQualifications = 2\n1: 0\n",
        "Type = 1\nJobs = 1\n0 5\nQualifications = 1\n2: 0\n",
        "Type = 1\nJobs = 2\n0 5\nQualifications = 1\n1: 0\n",
    ],
)
def test_invalid_file(text):
    with pytest.raises(ValueError):
        parse(text)


@pytest.mark.download
def test_unknown_instance():
    with pytest.raises(ValueError, match="data_1_23_40_66"):
        load("data_1")


def test_groups():
    # Task 1 ends when task 3 starts, so they don't overlap.
    data = make_data([(1, 0, 4), (2, 2, 9), (3, 4, 6), (4, 7, 8)], {1: [1, 2, 3, 4]})
    assert find_groups(data) == [{1, 2}, {2, 3}, {2, 4}]


def test_small_example_against_all_assignments():
    tasks = [(1, 0, 4), (2, 2, 9), (3, 4, 6), (4, 7, 8), (5, 8, 10), (6, 9, 12)]
    can_do = {1: [1, 3, 5], 2: [2, 4], 3: [3, 4, 6], 4: [1, 2, 5, 6]}
    data = make_data(tasks, can_do)
    best = min(
        len(set(workers))
        for workers in product(can_do, repeat=len(tasks))
        if is_valid(data, dict(enumerate(workers, start=1)))
    )
    model = solve(data)
    assert model.objective_value == pytest.approx(best)
    assert is_valid(data, get_assignment(model))


@pytest.mark.parametrize(
    ("name", "workers"),
    [
        ("data_1_23_40_66", 20),
        ("data_5_25_60_33", 20),
        pytest.param("data_6_48_80_66", 40, marks=pytest.mark.full_license),
        ("data_13_25_120_33", 20),
        pytest.param(
            "data_21_93_175_33",
            80,
            marks=[pytest.mark.download, pytest.mark.full_license],
        ),
    ],
)
def test_shift_minimization(name, workers):
    data = load(name)
    model = solve(data)
    reference = Published(workers, SMET, integer=True)
    assert reference.matches(model.objective_value)

    assignment = get_assignment(model)
    assert sorted(assignment) == data.tasks["task"].tolist()
    assert is_valid(data, assignment)
    assert reference.matches(len(set(assignment.values())))
