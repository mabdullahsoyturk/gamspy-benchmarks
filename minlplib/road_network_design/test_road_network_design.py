import pytest

from common.reference import Bounded
from minlplib.road_network_design.data_loader import load
from minlplib.road_network_design.gamspy_model import solve


def find_distances(data) -> dict[tuple[str, str], float]:
    """Return the shortest distance between all places."""
    places = sorted(set(data.roads["from"]) | set(data.roads["to"]))
    distance = {(i, j): 0.0 if i == j else float("inf") for i in places for j in places}
    for road in data.roads.itertuples(index=False):
        distance[road[0], road[1]] = distance[road[1], road[0]] = road.length
    for k in places:
        for i in places:
            for j in places:
                distance[i, j] = min(distance[i, j], distance[i, k] + distance[k, j])
    return distance


def test_road_network_design():
    data = load()
    model = solve(data)
    traffic = model.container["traffic"].toDict()
    capacity = model.container["capacity"].toDict()

    # All traffic arrives, on the shortest routes.
    distance = find_distances(data)
    length, share = {}, {}
    for start, end, miles, part in data.roads.itertuples(index=False):
        length[start, end] = length[end, start] = miles
        share[start, end] = share[end, start] = part
    for name, start, end, amount in data.trips.itertuples():
        flow = {road: traffic.get((name, *road), 0) for road in length}
        for place in {road[0] for road in length}:
            leaves = sum(x for road, x in flow.items() if road[0] == place)
            arrives = sum(x for road, x in flow.items() if road[1] == place)
            extra = amount * ((place == start) - (place == end))
            assert leaves - arrives == pytest.approx(extra, abs=1e-4)
        far = sum(length[road] * x for road, x in flow.items())
        assert far == pytest.approx(amount * distance[start, end], abs=1e-2)

    # The best capacity follows from the traffic, so the cost doesn't need the model.
    cost = 0.0
    for road, miles in length.items():
        total = sum(traffic.get((name, *road), 0) for name in data.trips.index)
        ratio = 4 * data.congestion / (data.investment * share[road])
        best = max(data.least_capacity, (ratio * total**3) ** 0.4)
        if total > 1:
            assert capacity[road] == pytest.approx(best, rel=1e-3)
        cost += miles * (
            data.investment * share[road] * best**0.5
            + data.travel * total
            + data.congestion * total * (total / best) ** 2
        )
    assert model.objective_value == pytest.approx(cost, abs=1e-3)
    # The README explains how the two values were found.
    reference = Bounded(8991.228, 8991.848, "all combinations of routes")
    assert reference.matches(model.objective_value)
