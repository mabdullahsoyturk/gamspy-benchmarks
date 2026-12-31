import gamspy as gp
import pytest

from common.reference import Published
from or_library.assignment.data_loader import load
from or_library.assignment.gamspy_model import build_model, get_assignment

OPTIMAL = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/assignopt.txt"


def test_parser():
    data = load("assign100")
    assert data.items == list(range(1, 101))
    assert len(data.costs) == 100 * 100
    # The first costs in the file are 52, 89, 40, and the 101st is 20.
    cost = data.costs.set_index(["item", "target"])["cost"]
    assert (cost[1, 1], cost[1, 2], cost[1, 3], cost[2, 1]) == (52, 89, 40, 20)


@pytest.mark.download
def test_parser_for_files_with_only_allowed_assignments():
    data = load("assignp800")
    assert len(data.items) == 800
    assert data.costs.head(3).to_numpy().tolist() == [
        [1, 1, 75],
        [1, 11, 18],
        [1, 30, 85],
    ]


@pytest.mark.parametrize("relax", [False, True], ids=["mip", "lp"])
@pytest.mark.parametrize(
    ("name", "value"),
    [
        pytest.param("assign100", 305, marks=pytest.mark.full_license),
        pytest.param("assign800", 1552, marks=pytest.mark.download),
        pytest.param("assignp800", 2239, marks=pytest.mark.download),
        pytest.param("assignp5000", 48533, marks=pytest.mark.download),
    ],
)
def test_assignment(name, value, relax):
    data = load(name)
    model = build_model(data, relax)
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(value, OPTIMAL, integer=True).matches(model.objective_value)

    if not relax:
        target = get_assignment(model)
        assert sorted(target) == sorted(target.values()) == data.items
        cost = data.costs.set_index(["item", "target"])["cost"]
        assert sum(cost[pair] for pair in target.items()) == value
