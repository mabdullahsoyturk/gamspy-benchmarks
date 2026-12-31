from itertools import permutations

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from or_library.common_due_date.data_loader import Data, load, load_file
from or_library.common_due_date.gamspy_model import build_model, get_starts

OWN_SOLVE = "solved to optimality with CPLEX"
LIST = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/schinfo.html, marked as optimal"


def find_cost(data: Data, starts: dict[int, int]) -> int:
    """Calculate the cost of a schedule without GAMSPy, and check that it is valid."""
    jobs = data.jobs.set_index("job")
    assert set(starts) == set(jobs.index)
    free = 0
    cost = 0
    for job, start in sorted(starts.items(), key=lambda item: item[1]):
        assert start >= free
        free = start + jobs["time"][job]
        cost += jobs["early_cost"][job] * max(data.due_date - free, 0)
        cost += jobs["late_cost"][job] * max(free - data.due_date, 0)
    return cost


def solve(data: Data) -> gp.Model:
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def test_parser():
    assert [len(jobs) for jobs in load_file("sch10")] == [10] * 10
    data = load("sch10-1-0.2")
    assert data.jobs.iloc[0].tolist() == [1, 20, 4, 5]
    assert data.jobs.iloc[-1].tolist() == [10, 13, 10, 1]
    assert data.jobs["time"].sum() == 116
    assert data.due_date == 23  # 0.2 * 116 = 23.2
    assert load("sch10-1-0.6").due_date == 69  # 0.6 * 116 = 69.6


@pytest.mark.parametrize("name", ["sch10", "sch10-1", "sch10-1-0.5", "sch10-x-0.4"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match=r"sch10-3-0\.4"):
        load(name)


@pytest.mark.parametrize("name", ["sch10-0-0.4", "sch10-11-0.4"])
def test_unknown_list(name):
    with pytest.raises(ValueError, match="1 to 10"):
        load(name)


@pytest.mark.parametrize("due_date", [0, 4, 9, 14, 30])
def test_small_example_against_all_schedules(due_date):
    jobs = pd.DataFrame(
        [(1, 4, 3, 2), (2, 2, 1, 6), (3, 5, 4, 3), (4, 3, 5, 1), (5, 1, 2, 2)],
        columns=["job", "time", "early_cost", "late_cost"],
    )
    data = Data(due_date, jobs)
    time = jobs.set_index("job")["time"]
    best = []
    for order in permutations(jobs["job"]):
        for begin in range(due_date + 1):
            starts = {}
            free = begin
            for job in order:
                starts[job] = free
                free += time[job]
            best.append(find_cost(data, starts))
    assert solve(data).objective_value == pytest.approx(min(best))


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("sch10-1-0.6", Published(841, LIST, integer=True)),
        ("sch10-1-0.8", Published(818, LIST, integer=True)),
        ("sch10-2-0.4", Published(615, LIST, integer=True)),
        ("sch10-1-0.2", Proven(1936, OWN_SOLVE, integer=True)),
        ("sch10-1-0.4", Proven(1025, OWN_SOLVE, integer=True)),
        # The library lists 4431, which isn't optimal.
        pytest.param(
            "sch20-1-0.2",
            Proven(4394, OWN_SOLVE, integer=True),
            marks=pytest.mark.full_license,
        ),
        pytest.param(
            "sch20-1-0.8",
            Proven(2986, OWN_SOLVE, integer=True),
            marks=pytest.mark.full_license,
        ),
    ],
)
def test_common_due_date(name, reference):
    data = load(name)
    model = solve(data)
    assert reference.matches(model.objective_value)
    assert reference.matches(find_cost(data, get_starts(model)))
