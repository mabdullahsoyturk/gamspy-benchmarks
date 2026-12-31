import itertools

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from minlplib.shared_protection_network.data_loader import Data, load
from minlplib.shared_protection_network.gamspy_model import (
    build_model,
    find_options,
    find_paths,
)


def network_cost(data: Data, chosen: pd.DataFrame, both_ways: bool = True) -> float:
    """Let each link fail, and return the cost of the capacity that this needs."""
    cost = {}
    for start, end, price in data.links.itertuples(index=False):
        cost[start, end] = cost[end, start] = price
    needed = dict.fromkeys(cost, 0)
    for a, b in data.links[["start", "end"]].itertuples(index=False):
        failed = {(a, b), (b, a)} if both_ways else {(a, b)}
        load_on = dict.fromkeys(cost, 0)
        for demand, working, backup in chosen.itertuples(index=False):
            amount = data.demands.loc[demand, "amount"]
            steps = list(itertools.pairwise(working))
            for step in steps:
                load_on[step] += amount
            if failed & set(steps):
                for step in itertools.pairwise(backup):
                    load_on[step] += amount
        needed = {step: max(needed[step], load_on[step]) for step in cost}
    return sum(cost[step] * needed[step] for step in cost)


@pytest.mark.full_license
def test_shared_protection_network():
    data = load()
    model = build_model(data)
    model.solve(options=gp.Options(relative_optimality_gap=0, threads=4))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(353410, "Belotti, Table 2, pacbell", integer=True)
    assert reference.matches(model.objective_value)

    choose = model.container["choose"].toDict()
    chosen = find_options(data).loc[[int(o) for o, x in choose.items() if x > 0.5]]
    assert chosen["demand"].to_list() == data.demands.index.to_list()
    links = set(data.links[["start", "end"]].itertuples(index=False, name=None))
    links |= {(end, start) for start, end in links}
    for demand, working, backup in chosen.itertuples(index=False):
        steps = []
        for path in (working, backup):
            start, end = data.demands.loc[demand, ["start", "end"]]
            assert (path[0], path[-1]) == (start, end)
            steps += [frozenset(step) for step in itertools.pairwise(path)]
            assert set(itertools.pairwise(path)) <= links
        assert len(set(steps)) == len(steps)
    assert network_cost(data, chosen) == pytest.approx(model.objective_value)


@pytest.mark.full_license
def test_minlplib_value():
    # In MINLPLib's instance, a link only fails for paths in one of its directions.
    data = load()
    model = build_model(data)
    m = model.container
    forward = [
        (option, f"{a}-{b}")
        for option, path in find_options(data)["working"].items()
        for a, b in itertools.pairwise(path)
        if int(a) < int(b)
    ]
    m["broken"].setRecords(forward)
    model.solve(options=gp.Options(relative_optimality_gap=0, threads=4))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(310340, "MINLPLib, telecomsp_pacbell", integer=True)
    assert reference.matches(model.objective_value)
    choose = m["choose"].toDict()
    chosen = find_options(data).loc[[int(o) for o, x in choose.items() if x > 0.5]]
    assert network_cost(data, chosen, both_ways=False) == pytest.approx(310340)
    assert network_cost(data, chosen) > 353410


def test_paths():
    data = Data(
        links=pd.DataFrame(
            [("1", "2", 1), ("2", "3", 1), ("1", "3", 1), ("3", "4", 1)],
            columns=["start", "end", "cost"],
        ),
        demands=pd.DataFrame(
            [("1", "3", 5)], ["1"], columns=["start", "end", "amount"]
        ),
    )
    assert sorted(find_paths(data, "1", "3")) == [["1", "2", "3"], ["1", "3"]]
    assert len(find_options(data)) == 2


def test_data():
    # The sums of the numbers in the source file
    data = load()
    assert len(data.links) == 21
    assert data.links["cost"].sum() == 3070
    assert (data.links["start"].astype(int) < data.links["end"].astype(int)).all()
    assert len(data.demands) == 42
    assert data.demands["amount"].sum() == 541
    # There is a demand in both directions between any two of these seven nodes.
    nodes = ["1", "4", "6", "8", "9", "11", "15"]
    pairs = list(data.demands[["start", "end"]].itertuples(index=False, name=None))
    assert pairs == list(itertools.permutations(nodes, 2))
    assert len(find_options(data)) == 3532
