import gamspy as gp
import pytest

from common.reference import Published
from or_library.unconstrained_binary_quadratic_programming.data_loader import (
    load,
    load_file,
)
from or_library.unconstrained_binary_quadratic_programming.gamspy_model import (
    build_model,
    get_chosen,
)

BIQ_MAC = "Biq Mac Library, tables 1 and 2, https://biqmac.aau.at/biqmaclib.pdf"


def test_parser():
    problems = load_file("bqp50")
    assert len(problems) == 10
    assert all(len(data.items) == 50 for data in problems)

    values = load("bqp50-1").values.set_index(["item", "other"])["value"]
    assert values.index.is_unique
    # The first pair in the file, which counts in both directions
    assert values[1, 4] == values[4, 1] == 39


@pytest.mark.parametrize("name", ["bqp50", "bqp50-0", "bqp50-11", "bqp50-x"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="bqp50-1 to bqp50-10"):
        load(name)


@pytest.mark.parametrize(
    ("name", "best"),
    [
        ("bqp50-1", 2098),
        ("bqp50-2", 3702),
        ("bqp50-3", 4626),
        pytest.param("bqp100-1", 7970, marks=pytest.mark.download),
        pytest.param("bqp100-2", 11036, marks=pytest.mark.download),
        pytest.param("bqpgka-8", 11109, marks=pytest.mark.download),
        pytest.param("bqpgka-19", 5058, marks=pytest.mark.download),
    ],
)
def test_unconstrained_binary_quadratic_programming(name, best):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert Published(best, BIQ_MAC, integer=True).matches(model.objective_value)

    chosen = set(get_chosen(model))
    total = sum(
        value
        for item, other, value in data.values.itertuples(index=False)
        if item in chosen and other in chosen
    )
    assert total == best
