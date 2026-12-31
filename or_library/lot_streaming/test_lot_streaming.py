from itertools import pairwise, permutations

import gamspy as gp
import pandas as pd
import pytest

from common import instances
from common.reference import Published
from or_library.lot_streaming.data_loader import HERE, Data, load, names
from or_library.lot_streaming.gamspy_model import build_model, get_sublots

SOURCE = (
    "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/LS_description.pdf, "
    "tables A, B, C, E, F, G and H"
)


def find_makespan(data: Data, sublots: list[tuple[int, float]]) -> float:
    """Calculate when everything is done, without GAMSPy."""
    time = data.times.set_index(["product", "machine"])["time"].to_dict()
    free = dict.fromkeys(data.machines, 0.0)  # when each machine has finished
    for product, size in sublots:
        ready = 0.0
        for machine in data.machines:
            ready = max(ready, free[machine]) + size * time[product, machine]
            free[machine] = ready
    return free[data.machines[-1]]


def solve(data: Data, separate: bool = False) -> gp.Model:
    model = build_model(data, separate)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def test_parser():
    assert instances.names(HERE) == ["LS_prob"]
    assert len(names("LS_prob")) == 400
    # The library's description shows the numbers in this problem.
    data = load("LS_prob-3_4_10-2")
    assert data.sublots == 2
    assert data.products["items"].tolist() == [32, 38, 18]
    assert data.machines == [1, 2, 3, 4]
    assert data.times["time"].tolist() == [3, 10, 12, 7, 10, 1, 6, 10, 6, 3, 12, 11]


@pytest.mark.parametrize(
    "name", ["LS_prob", "LS_prob-2_3_1", "LS_prob-2_3_1-x", "LS_prob-9_9_9-1"]
)
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="2_3_1-4"):
        load(name)


@pytest.mark.parametrize("sublots", ["0", "00"])
def test_no_sublots(sublots):
    with pytest.raises(ValueError, match="at least one sublot"):
        load(f"LS_prob-2_3_1-{sublots}")


@pytest.mark.parametrize("separate", [False, True])
@pytest.mark.parametrize("shape", [(4, 3), (2, 6)])
def test_one_sublot_against_all_orders(shape, separate):
    # With one sublot for each product, only the order of the products matters.
    # With 6 machines and 2 products, there are more machines than positions.
    products, machines = (list(range(1, count + 1)) for count in shape)
    items = pd.DataFrame(
        [(j, 2 + 3 * j % 7) for j in products], columns=["product", "items"]
    )
    times = pd.DataFrame(
        [(j, k, 1 + (5 * j * k + j * j) % 9) for j in products for k in machines],
        columns=["product", "machine", "time"],
    )
    data = Data(1, items, machines, times)
    size = items.set_index("product")["items"].to_dict()
    best = min(
        find_makespan(data, [(j, size[j]) for j in order])
        for order in permutations(products)
    )
    assert solve(data, separate).objective_value == pytest.approx(best)


@pytest.mark.parametrize(
    ("name", "separate", "value"),
    [
        ("LS_prob-2_3_1-1", False, 418),
        ("LS_prob-2_3_1-4", False, 242.05),
        ("LS_prob-2_3_1-4", True, 250.13),
        ("LS_prob-2_3_1-7", False, 229.92),
        ("LS_prob-2_3_1-7", True, 236.99),
        ("LS_prob-2_10_10-7", False, 600.01),
        ("LS_prob-3_3_1-3", False, 512.57),
        ("LS_prob-3_3_1-3", True, 522.32),
        ("LS_prob-3_10_1-3", False, 1570.87),
        ("LS_prob-3_10_1-3", True, 1583.03),
    ],
)
def test_lot_streaming(name, separate, value):
    data = load(name)
    model = solve(data, separate)
    reference = Published(value, SOURCE)
    assert reference.matches(model.objective_value)

    sublots = get_sublots(model)
    order = [product for product, _ in sublots]
    for product, items in data.products.itertuples(index=False):
        sizes = [size for j, size in sublots if j == product]
        assert len(sizes) == data.sublots
        assert min(sizes) >= 0
        assert sum(sizes) == pytest.approx(items)
    if separate:
        changes = sum(a != b for a, b in pairwise(order))
        assert changes == len(data.products) - 1
    assert reference.matches(find_makespan(data, sublots))
