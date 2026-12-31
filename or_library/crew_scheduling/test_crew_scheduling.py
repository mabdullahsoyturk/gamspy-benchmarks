from itertools import pairwise

import gamspy as gp
import pytest

from common.reference import Proven, Published
from or_library.crew_scheduling.data_loader import load
from or_library.crew_scheduling.gamspy_model import build_model, get_schedules

OPT100 = "https://scmopt.github.io/opt100/80csp.html"
OWN_SOLVE = "solved to optimality with CPLEX"


def solve(name, crews):
    data = load(name)
    model = build_model(data, crews)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    return data, model


def test_parser():
    data = load("csp50")
    assert (len(data.tasks), data.time_limit, len(data.transitions)) == (50, 480, 173)
    # First and last line of the tasks and the transitions
    assert data.tasks.iloc[0].tolist() == [1, 1, 144]
    assert data.transitions.iloc[-1].tolist() == [47, 50, 27]


@pytest.mark.parametrize(
    ("name", "crews", "reference"),
    [
        ("csp50", 27, Published(3139, OPT100, integer=True)),
        ("csp50", 28, Proven(2706, OWN_SOLVE, integer=True)),
        ("csp50", 30, Proven(2092, OWN_SOLVE, integer=True)),
        pytest.param(
            "csp100",
            44,
            Proven(4812, OWN_SOLVE, integer=True),
            marks=pytest.mark.download,
        ),
        pytest.param(
            "csp150",
            75,
            Proven(4981, OWN_SOLVE, integer=True),
            marks=pytest.mark.download,
        ),
    ],
)
def test_crew_scheduling(name, crews, reference):
    data, model = solve(name, crews)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert reference.matches(model.objective_value)

    schedules = get_schedules(model)
    assert len(schedules) == crews
    done = sorted(task for schedule in schedules for task in schedule)
    assert done == data.tasks["task"].tolist()

    tasks = data.tasks.set_index("task")
    costs = data.transitions.set_index(["task", "next"])["cost"]
    total = 0
    for schedule in schedules:
        time = tasks.loc[schedule[-1], "finish"] - tasks.loc[schedule[0], "start"]
        assert time <= data.time_limit
        # A pair that isn't in the file raises a KeyError.
        total += sum(costs[pair] for pair in pairwise(schedule))
    assert reference.matches(total)


def test_too_few_crews():
    _, model = solve("csp50", 26)
    assert model.status == gp.ModelStatus.IntegerInfeasible
