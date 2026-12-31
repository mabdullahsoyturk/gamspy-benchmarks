import math
from itertools import pairwise

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.toll_booths.data_loader import Data, load
from miplib.toll_booths.gamspy_model import MIN_FLOW, build_model, solve


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)

    toll = model.container["toll"].records.set_index(["i", "j"])["level"]
    toll = toll[toll > 1e-6]
    assert len(toll) <= round(model.objective_value)
    assert (toll <= data.highest_toll + 1e-6).all()
    check_paths(data, toll)


def check_paths(data: Data, toll: pd.Series):
    """Check that the used roads of each group are on cheapest paths."""
    toll = toll.to_dict()
    price = {road: delay + toll.get(road, 0) for road, delay in data.delay.items()}
    for _, flow in data.flow.groupby("group"):
        used = flow[flow > MIN_FLOW].droplevel("group")
        # The group starts where more traffic leaves than arrives.
        leaves, arrives = used.groupby("from").sum(), used.groupby("to").sum()
        origin = leaves.sub(arrives, fill_value=0).idxmax()
        cost = {origin: 0}
        changed = True
        while changed:
            changed = False
            for (start, end), extra in price.items():
                through = cost.get(start, math.inf) + extra
                if through < cost.get(end, math.inf):
                    cost[end], changed = through, True
        for start, end in used.index:
            through = cost[start] + price[start, end]
            assert cost[end] == pytest.approx(through, abs=1e-5)


def make_data(delay: dict, paths: dict[str, list[str]], highest_toll: float) -> Data:
    """Make data in which each group uses some paths, such as ``acd``."""
    roads = pd.Series(delay, name="delay").rename_axis(["from", "to"])
    index = pd.MultiIndex.from_tuples(
        [(group, *road) for group in paths for road in delay],
        names=["group", "from", "to"],
    )
    flow = pd.Series(0.0, index=index, name="flow")
    for group, all_paths in paths.items():
        for path in all_paths:
            for road in pairwise(path):
                flow[(group, *road)] += 1
    return Data(highest_toll, roads, flow, (0 * flow).rename("tolerance"))


# There are three ways from a to d: abd takes 4, acd takes 5 and abcd takes 3.
DELAY = {
    ("a", "b"): 1,
    ("b", "d"): 3,
    ("a", "c"): 4,
    ("c", "d"): 1,
    ("b", "c"): 1,
}


@pytest.mark.parametrize(
    ("paths", "highest_toll", "booths"),
    [
        # The shortest path needs no toll.
        (["abcd"], 10, 0),
        # A toll of at least 1 between b and c makes abd the best path.
        (["abd"], 10, 1),
        # The toll is too low, so the road between c and d also needs one.
        (["abd"], 0.5, 2),
        # Two tolls are needed if all three paths are used.
        (["abd", "acd", "abcd"], 10, 2),
    ],
)
def test_small_network(paths: list[str], highest_toll: float, booths: int):
    data = make_data(DELAY, {"1": paths}, highest_toll)
    check(data, Proven(booths, "by hand", integer=True))


@pytest.mark.parametrize(
    ("paths", "results"),
    [
        (["abd"], [(0.9, 1), (1, 0)]),
        # With two used paths, the tolerance must be a limit in both directions.
        (["abd", "acd"], [(0.2, 2), (0.4, 2), (0.6, 1), (1, 1)]),
    ],
)
def test_tolerance(paths: list[str], results: list[tuple[float, int]]):
    data = make_data(DELAY, {"1": paths}, 10)
    for tolerance, booths in results:
        data.tolerance[:] = tolerance
        model = build_model(data)
        solve(model)
        assert round(model.objective_value) == booths


@pytest.mark.download
def test_default_instance():
    check(load(), Published(32, "submission to MIPLIB", integer=True))


@pytest.mark.download
def test_data():
    data = load()
    assert data.highest_toll == 1
    assert len(data.delay) == 76
    assert data.delay["1", "2"] == 0.06006743
    assert len(data.flow) == 24 * 76
    assert data.flow["1", "1", "3"] == 6.2
    assert (data.tolerance == 0).all()
    data = load("hull")
    tolerance = data.tolerance[data.flow > MIN_FLOW]
    assert (tolerance > 0).sum() == 32
    assert tolerance.max() == 0.3
