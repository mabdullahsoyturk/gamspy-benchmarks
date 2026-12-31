from dataclasses import replace

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.generalized_pooling.data_loader import Data, load
from minlplib.generalized_pooling.gamspy_model import build_models, solve

COST = {"lee1": -4640.082413, "lee2": -3849.265424, "meyer4": 1086187.137}
BOUND = {"lee1": -4717.0130, "lee2": -3882.3744, "meyer4": 1086187.137}
INSTANCE = {
    "lee1": "genpooling_lee1",
    "lee2": "genpooling_lee2",
    "meyer4": "genpooling_meyer04",
}


def follow_flows(data: Data, flow: dict, quality: dict) -> float:
    """Mix the flows, check all limits, and return the cost."""
    links = data.links.set_index(["start", "end"])
    flow = {pipe: value for pipe, value in flow.items() if value > 1e-6}
    cost = 0
    for pipe, value in flow.items():
        assert value >= links.loc[pipe, "least"] - 1e-6
        cost += links.loc[pipe, "cost"] * value + links.loc[pipe, "fixed_cost"]

    def out_of(node: str) -> float:
        return sum(value for (start, _), value in flow.items() if start == node)

    def into(node: str) -> dict:
        return {start: value for (start, end), value in flow.items() if end == node}

    for feed, row in data.feeds.iterrows():
        assert out_of(feed) <= row["most"] + 1e-6
        cost += row["fixed_cost"] * (out_of(feed) > 0)
    for pool, row in data.pools.iterrows():
        assert sum(into(pool).values()) == pytest.approx(out_of(pool), abs=1e-6)
        assert out_of(pool) <= row["most"] + 1e-6
        cost += row["cost"] * out_of(pool) + row["fixed_cost"] * (out_of(pool) > 0)
    for product, row in data.products.iterrows():
        assert sum(into(product).values()) == pytest.approx(row["amount"])
        cost -= row["price"] * row["amount"]

    for k in data.highest.columns:
        value_of = data.feed_quality[k].to_dict()
        value_of |= {pool: quality[pool, k] for pool in data.pools.index}

        def mixed(node: str, value_of: dict = value_of) -> float:
            return sum(value_of[start] * x for start, x in into(node).items())

        for pool in data.pools.index:
            left = (1 - data.removal.loc[pool, k]) * mixed(pool)
            assert left == pytest.approx(value_of[pool] * out_of(pool), abs=1e-3)
        for product, row in data.products.iterrows():
            value = mixed(product) / row["amount"]
            assert value >= data.lowest.loc[product, k] - 1e-6
            assert value <= data.highest.loc[product, k] + 1e-6
    return cost


@pytest.mark.parametrize("name", COST)
def test_generalized_pooling(name: str):
    data = load(name)
    relaxation, exact = build_models(data)
    bound = solve(relaxation, exact)
    assert exact.status == gp.ModelStatus.OptimalLocal
    reference = Published(COST[name], f"MINLPLib, {INSTANCE[name]}")
    assert reference.matches(exact.objective_value)
    assert exact.objective_value == pytest.approx(COST[name], rel=1e-8)
    assert bound == pytest.approx(BOUND[name], rel=2e-6)

    m = exact.container
    cost = follow_flows(data, m["flow"].toDict(), m["quality"].toDict())
    assert cost == pytest.approx(exact.objective_value, rel=1e-7)


def test_limits():
    # Here, the lower quality limits and the smallest flow of a pipe matter.
    data = load("lee1")
    data = replace(
        data,
        lowest=data.lowest - 0.02,
        highest=data.highest + 0.1,
        links=data.links.assign(least=90),
    )
    relaxation, exact = build_models(data)
    bound = solve(relaxation, exact)
    assert exact.status == gp.ModelStatus.OptimalLocal
    assert bound <= exact.objective_value < COST["lee1"]
    m = exact.container
    cost = follow_flows(data, m["flow"].toDict(), m["quality"].toDict())
    assert cost == pytest.approx(exact.objective_value, rel=1e-7)


def test_data():
    # The sums of the numbers in the source files
    lee1, lee2, meyer = (load(name) for name in COST)
    assert lee1.feed_quality.sum().to_list() == pytest.approx([2.34, 2.66])
    assert lee1.highest.sum().to_list() == pytest.approx([1.27, 1.73])
    assert lee2.feed_quality.sum().to_list() == pytest.approx([1.4694, 1.8897, 1.6409])
    assert lee2.highest.sum().to_list() == pytest.approx([0.85, 1.01, 1.14])
    pools, feeds = ["P1", "P2", "P3", "P4"], ["F1", "F2", "F3", "F4", "F5"]
    for lee in (lee1, lee2):
        assert lee.highest.equals(lee.lowest)
        assert lee.products["price"].to_list() == [10.5, 11.2, 12.5]
        assert lee.products["amount"].to_list() == [229, 173, 284]
        assert lee.feeds["fixed_cost"].to_list() == [260, 70, 150, 190, 110]
        assert lee.pools["fixed_cost"].to_list() == [310, 470, 380, 510]
        by_pool = lee.links.groupby("end")["cost"].sum()[pools]
        assert by_pool.to_list() == pytest.approx([18.6, 28.2, 22.81, 30.61])
        by_feed = lee.links.groupby("start")["cost"].sum()[feeds]
        assert by_feed.to_list() == pytest.approx([33.4, 9, 19.28, 24.4, 14.14])
        assert len(lee.links) == 5 * 4 + 4 * 3

    assert meyer.feeds["most"].to_list() == [20, 50, 47.5, 28, 100, 30, 25]
    assert meyer.products["amount"].to_list() == [300.5]
    assert meyer.feed_quality.sum().to_list() == [4050, 4180, 3450]
    assert meyer.removal.sum().to_list() == pytest.approx([1.79, 2.96, 2.15])
    assert meyer.highest.loc["S1"].to_list() == [5, 5, 10]
    assert meyer.pools["cost"].to_list() == [1102.9, 2895.2, 1102.9, 1102.9]
    assert meyer.pools["fixed_cost"].to_list() == [13972, 36676, 13972, 13972]
    # Distances: feeds to product, pools to product, between pools, feeds to pools
    distance = 630 + 505 + 1640 + 4140
    assert meyer.links["cost"].sum() == pytest.approx(distance * 3603.4 / 3600)
    assert meyer.links["fixed_cost"].sum() == pytest.approx(distance * 124.6)
    assert len(meyer.links) == 7 + 4 + 12 + 28
