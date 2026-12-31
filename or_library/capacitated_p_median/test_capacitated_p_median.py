import math
from collections import Counter

import gamspy as gp
import pytest

from common.reference import Published
from or_library.capacitated_p_median.data_loader import load, load_file
from or_library.capacitated_p_median.gamspy_model import build_model, get_assignment

BEST_KNOWN = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/pmedcap1.txt"


def test_parser():
    problems = load_file("pmedcap1")
    assert list(problems) == [str(number) for number in range(1, 21)]
    data = problems["1"]
    assert (len(data.customers), data.p, data.capacity) == (50, 5, 120)
    assert data.customers.iloc[1].tolist() == [2, 80, 25, 14]
    distance = data.distances.set_index(["customer", "median"])["distance"]
    # Customers 1 and 2 are at (2, 62) and (80, 25). The distance is 86.3.
    assert (distance[1, 1], distance[1, 2]) == (0, 86)


@pytest.mark.parametrize("name", ["pmedcap1", "pmedcap1-21"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="pmedcap1-1 to pmedcap1-20"):
        load(name)


@pytest.mark.full_license
@pytest.mark.parametrize(
    ("name", "value"),
    [("pmedcap1-1", 713), ("pmedcap1-5", 664), ("pmedcap1-11", 1006)],
)
def test_capacitated_p_median(name, value):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(value, BEST_KNOWN, integer=True)
    assert data.best_known == value
    assert reference.matches(model.objective_value)

    # Check the solution against the data, without GAMSPy.
    assignment = get_assignment(model)
    customers = data.customers.set_index("customer")
    assert set(assignment) == set(customers.index)
    assert len(set(assignment.values())) <= data.p
    demand = Counter()
    for customer, median in assignment.items():
        demand[median] += customers["demand"][customer]
    assert max(demand.values()) <= data.capacity
    places = customers[["x", "y"]].apply(tuple, axis=1)
    total = sum(
        math.floor(math.dist(places[i], places[j])) for i, j in assignment.items()
    )
    assert reference.matches(total)
