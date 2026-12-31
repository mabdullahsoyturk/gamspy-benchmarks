from itertools import product

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Proven
from or_library.concave_cost_network_flow.data_loader import Data, load, names, parse
from or_library.concave_cost_network_flow.gamspy_model import build_model, get_flows


def find_cost(data: Data, suppliers: dict[int, int]) -> float | None:
    """Return the cost if each customer has this supplier, without the model.

    There is no result if some customers aren't connected to the source.
    """
    costs = {(row.start, row.end): row for row in data.arcs.itertuples()}
    flows = dict.fromkeys(suppliers, 0)
    for customer, demand in data.demand.itertuples(index=False):
        node, steps = customer, 0
        while node != data.source:
            if (suppliers[node], node) not in costs or steps > len(suppliers):
                return None
            flows[node] += demand
            node, steps = suppliers[node], steps + 1
    arcs = [(costs[suppliers[node], node], flow) for node, flow in flows.items()]
    return sum(-arc.a * flow**2 + arc.b * flow + arc.c for arc, flow in arcs)


def check_flows(data: Data, flows: dict[tuple[int, int], int]) -> float:
    """Check the flows without the model, and return their total cost."""
    suppliers = {end: start for start, end in flows}
    assert len(suppliers) == len(flows) == len(data.demand)
    for customer, demand in data.demand.itertuples(index=False):
        onward = sum(flow for (start, _), flow in flows.items() if start == customer)
        assert flows[suppliers[customer], customer] == demand + onward
    cost = find_cost(data, suppliers)
    assert cost is not None
    return cost


def find_cheapest(data: Data) -> float:
    """Return the lowest cost, by trying all ways to choose the suppliers."""
    customers = data.demand["node"].tolist()
    suppliers = [
        data.arcs.query("end == @customer")["start"].tolist() for customer in customers
    ]
    found = [
        find_cost(data, dict(zip(customers, chosen, strict=True)))
        for chosen in product(*suppliers)
    ]
    return min((cost for cost in found if cost is not None), default=float("inf"))


def make_random(seed: int) -> Data:
    """Return a small problem with 5 customers."""
    random = np.random.default_rng(seed)
    arcs = [
        (
            start,
            end,
            int(random.integers(0, 4)),
            int(random.integers(1, 40)),
            int(random.integers(0, 60)),
        )
        for start in range(1, 7)
        for end in range(1, 6)
        if start != end and random.random() < 0.6
    ]
    return Data(
        pd.DataFrame(
            enumerate(random.integers(1, 6, 5).tolist(), start=1),
            columns=["node", "demand"],
        ),
        6,
        pd.DataFrame(arcs, columns=["start", "end", "a", "b", "c"]),
    )


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    assert len(names()) == 240
    data = load("CCNFP10g1a-1")
    assert data.source == 10
    assert data.demand["demand"].tolist() == [2, 3, 1, 3, 5, 1, 4, 4, 1]
    assert len(data.arcs) == 33
    assert data.arcs.iloc[0].tolist() == [1, 2, 6, 37, 11100]


def test_functions():
    first, second, third = (load(f"CCNFP10g1a-{k}").arcs for k in (1, 2, 3))
    assert (second["c"] == 0).all() and (third["a"] == 0).all()
    assert second[["a", "b"]].equals(first[["a", "b"]])
    assert third[["b", "c"]].equals(first[["b", "c"]])


@pytest.mark.parametrize(("name", "size"), [("CCNFP19g1a", 19), ("CCNFP30g4a", 30)])
def test_unusual_files(name, size):
    # One has no number of nodes, and the other has more text and numbers.
    data = load(f"{name}-1")
    assert data.source == size
    assert len(data.demand) == size - 1


@pytest.mark.parametrize("name", ["CCNFP10g1a", "CCNFP10g1a-4", "CCNFP11g1a-1"])
def test_wrong_name(name):
    with pytest.raises(ValueError, match="name"):
        load(name)


@pytest.mark.parametrize(
    ("demand", "costs", "message"),
    [
        ("3 1 1", "0 1 1 0 1", "sizes|match"),
        ("4 1 1", "0 1 1 0 1 1", "match"),
        ("3 1 1 1", "0 1 1 0 1 1", "sizes"),
        ("3 1 0", "0 1 1 0 1 1", "positive"),
    ],
)
def test_wrong_file(demand, costs, message):
    text = demand + "\n" + f"A Component\n{costs}\n" * 3
    with pytest.raises(ValueError, match=message):
        parse(text, 1)


@pytest.mark.parametrize("seed", [3000, 3001])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    cheapest = find_cheapest(data)
    assert solve(model) == pytest.approx(cheapest)
    assert check_flows(data, get_flows(model)) == cheapest


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("CCNFP10g1a-1", 109945),
        ("CCNFP10g1a-2", -24053),
        ("CCNFP10g1a-3", 120950),
        ("CCNFP15g5b-1", -107963),
        pytest.param("CCNFP25g1a-3", 359743, marks=pytest.mark.full_license),
        pytest.param("CCNFP25g5a-1", -398613, marks=pytest.mark.full_license),
    ],
)
def test_proven(name, value):
    data = load(name)
    model = build_model(data)
    reference = Proven(value, "our own solve", integer=True)
    assert reference.matches(solve(model))
    assert reference.matches(check_flows(data, get_flows(model)))
