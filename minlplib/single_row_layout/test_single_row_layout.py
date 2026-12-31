from collections.abc import Sequence
from itertools import combinations, permutations, product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from minlplib.single_row_layout.data_loader import Data, load
from minlplib.single_row_layout.gamspy_model import OPTIONS, build_model, find_order


def find_cost(data: Data, order: Sequence[int]) -> float:
    """Return the weighted distances for departments on a line in this order."""
    center, end = {}, 0.0
    for department in order:
        center[department] = end + data.lengths[department] / 2
        end += data.lengths[department]
    return sum(
        weight * abs(center[first] - center[second])
        for first, second, weight in data.weights.itertuples(index=False)
    )


@pytest.mark.full_license
def test_single_row_layout():
    data = load("faclay20h")
    model = build_model(data)
    model.solve(**OPTIONS)
    assert model.status == gp.ModelStatus.OptimalGlobal
    published = Published(15549, "MINLPLib, faclay20h", integer=True)
    assert published.matches(model.objective_value)

    # Place the departments on a line and measure the distances.
    order = find_order(model)
    assert sorted(order) == list(data.lengths.index)
    assert find_cost(data, order) == pytest.approx(model.objective_value, abs=1e-6)


def test_all_orders():
    """The constraints for four departments allow all orders and nothing else."""
    departments = range(1, 5)
    weights = pd.DataFrame(combinations(departments, 2), columns=["first", "second"])
    data = Data(pd.Series(1.0, index=departments), weights.assign(weight=1))
    m = build_model(data).container
    i, j, d, between = m["i"], m["j"], m["d"], m["between"]
    wanted = gp.Set(m, "wanted", domain=[i, j, d])
    model = gp.Model(
        m,
        "closest",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=gp.Sum(wanted[i, j, d], between[i, j, d]),
    )
    # Choose who is between the others in each triple. One solution has all four.
    choices = [
        [(a, b, c), (a, c, b), (b, c, a)] for a, b, c in combinations(departments, 3)
    ]
    allowed = set()
    for choice in product(*choices):
        wanted.setRecords(choice)
        model.solve(options=gp.Options(relative_optimality_gap=0))
        assert model.status == gp.ModelStatus.OptimalGlobal
        if round(model.objective_value) == len(choice):
            allowed.add(frozenset(choice))
    orders = {
        frozenset(
            (*sorted((order[a], order[c])), order[b])
            for a, b, c in combinations(range(4), 3)
        )
        for order in permutations(departments)
    }
    assert allowed == orders
    assert len(orders) == 12
