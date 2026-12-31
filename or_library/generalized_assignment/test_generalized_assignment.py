import gamspy as gp
import pytest

from common.reference import Proven, Published
from or_library.generalized_assignment.data_loader import load, load_file
from or_library.generalized_assignment.gamspy_model import build_model, get_assignment

OPTIMAL = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/gapinfo.html"


def test_parser():
    problems = load_file("gap1")
    assert len(problems) == 5
    data = load("gap1-1")
    assert data.maximize
    assert data.jobs == list(range(1, 16))
    # The first agent's profits start with 17, 21, 22 and its usage with 8, 15, 14.
    assert data.values["value"].tolist()[:3] == [17, 21, 22]
    assert data.usage["amount"].tolist()[:3] == [8, 15, 14]
    assert data.capacity["capacity"].tolist() == [36, 34, 38, 27, 33]


@pytest.mark.parametrize("name", ["gap1", "gap1-0", "gap1-6"])
def test_unknown_problems_are_rejected(name):
    with pytest.raises(ValueError, match="gap1-1 to gap1-5"):
        load(name)


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("gap1-1", Published(336, OPTIMAL, integer=True)),
        ("gap1-2", Published(327, OPTIMAL, integer=True)),
        ("gap1-3", Published(339, OPTIMAL, integer=True)),
        ("gap1-4", Published(341, OPTIMAL, integer=True)),
        ("gap1-5", Published(326, OPTIMAL, integer=True)),
        pytest.param(
            "gap12-1",
            Published(1451, OPTIMAL, integer=True),
            marks=pytest.mark.download,
        ),
        pytest.param(
            "gapc-1",
            Proven(1931, "solved to optimality with CPLEX", integer=True),
            marks=pytest.mark.download,
        ),
    ],
)
def test_generalized_assignment(name, reference):
    data = load(name)
    model = build_model(data)
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert reference.matches(model.objective_value)

    agent = get_assignment(model)
    assert sorted(agent) == data.jobs
    chosen = [(agent[job], job) for job in data.jobs]
    values = data.values.set_index(["agent", "job"])["value"]
    assert values.loc[chosen].sum() == reference.value
    used = data.usage.set_index(["agent", "job"])["amount"].loc[chosen]
    capacity = data.capacity.set_index("agent")["capacity"]
    for number, amount in used.groupby("agent").sum().items():
        assert amount <= capacity[number]
