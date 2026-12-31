"""Capacitated vehicle routing: find the shortest routes that bring goods from a depot
to all customers, if the load of a vehicle and the time of a route are limited."""

import sys
from math import ceil

import gamspy as gp

from tsplib.capacitated_vehicle_routing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    capacity = data.capacity

    # Sets
    i = gp.Set(m, "i", records=data.demand["place"], description="places")
    j = gp.Alias(m, "j", i)
    customer = gp.Set(m, "customer", domain=i, description="all places but the depot")
    customer[i] = i.val > 0

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=i, records=data.demand, description="demand of a customer"
    )
    distance = gp.Parameter(
        m,
        "distance",
        domain=[i, j],
        records=data.distance,
        description="distance between places i and j",
    )
    road = gp.Set(
        m,
        "road",
        domain=[i, j],
        description="each pair of places that fit in one vehicle, once",
    )
    road[i, j] = (i.val < j.val) & (demand[i] + demand[j] <= capacity)

    # Variables
    drive = gp.Variable(
        m,
        "drive",
        type="integer",
        domain=[i, j],
        description="how often a vehicle drives between places i and j",
    )
    drive.up[road] = 1
    # A route with one customer goes there and back on the same road.
    drive.up["0", j] = 2
    routes = gp.Variable(m, "routes", type="integer", description="number of routes")
    routes.lo[...] = ceil(data.demand["demand"].sum() / capacity)
    routes.up[...] = data.vehicles or len(data.demand) - 1
    goods = gp.Variable(
        m,
        "goods",
        domain=[i, j],
        description="flow of goods from i to j, negative if it goes from j to i",
    )

    # Equations
    visit = gp.Equation(
        m, "visit", domain=i, description="a vehicle comes to each customer and leaves"
    )
    visit[customer[i]] = (
        gp.Sum(road[i, j], drive[i, j]) + gp.Sum(road[j, i], drive[j, i]) == 2
    )
    count_routes = gp.Equation(
        m, "count_routes", description="each route leaves the depot and returns"
    )
    count_routes[...] = gp.Sum(road["0", j], drive["0", j]) == 2 * routes

    # Goods come from the depot along both ends of a route. Each end can bring as much
    # as a vehicle holds, and each customer takes twice its demand. So the demand on a
    # route is at most the capacity. A circle without the depot gets no goods.
    take_goods = gp.Equation(
        m,
        "take_goods",
        domain=i,
        description="a customer takes twice its demand from the flow",
    )
    take_goods[customer[i]] = (
        gp.Sum(road[j, i], goods[j, i]) - gp.Sum(road[i, j], goods[i, j])
        == 2 * demand[i]
    )
    limit_goods = gp.Equation(
        m,
        "limit_goods",
        domain=[i, j],
        description="the flow after i is what is left after i took its goods",
    )
    limit_goods[road[i, j]] = goods[i, j] <= (capacity - 2 * demand[i]) * drive[i, j]
    limit_goods_back = gp.Equation(
        m, "limit_goods_back", domain=[i, j], description="the same from j to i"
    )
    limit_goods_back[road[i, j]] = (
        -goods[i, j] <= (capacity - 2 * demand[j]) * drive[i, j]
    )
    if data.max_time is not None:
        add_time_limit(m, data.max_time, data.drop_time)

    return gp.Model(
        m,
        "vehicle_routing",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(road[i, j], distance[i, j] * drive[i, j]),
    )


def add_time_limit(m: gp.Container, max_time: float, drop_time: float) -> None:
    """Limit the time of each route. A distance of 1 takes a time of 1.

    It works like the goods: the time flows from the depot into both ends of a route, at
    most max_time into each one. Both places at a road take its time, so it is counted
    twice. A customer also takes the drop time twice.
    """
    i, j, customer, road = m["i"], m["j"], m["customer"], m["road"]
    distance, drive = m["distance"], m["drive"]
    drop = gp.Parameter(m, "drop", domain=i, description="time at a customer")
    drop[customer] = drop_time
    time = gp.Variable(
        m,
        "time",
        domain=[i, j],
        description="flow of time from i to j, negative if it goes from j to i",
    )
    take_time = gp.Equation(
        m,
        "take_time",
        domain=i,
        description="a customer takes the time of its roads and twice its drop time",
    )
    take_time[customer[i]] = (
        gp.Sum(road[j, i], time[j, i] - distance[j, i] * drive[j, i])
        - gp.Sum(road[i, j], time[i, j] + distance[i, j] * drive[i, j])
        == 2 * drop[i]
    )
    # When the flow leaves place i, the way from the depot to i was already taken twice,
    # the drop time at i twice, and the road to j once.
    limit_time = gp.Equation(
        m,
        "limit_time",
        domain=[i, j],
        description="the flow after i is what is left after i took its time",
    )
    limit_time[road[i, j]] = (
        time[i, j]
        <= (max_time - 2 * distance["0", i] - 2 * drop[i] - distance[i, j])
        * drive[i, j]
    )
    limit_time_back = gp.Equation(
        m, "limit_time_back", domain=[i, j], description="the same from j to i"
    )
    limit_time_back[road[i, j]] = (
        -time[i, j]
        <= (max_time - 2 * distance["0", j] - 2 * drop[j] - distance[i, j])
        * drive[i, j]
    )


def get_routes(model: gp.Model) -> list[list[int]]:
    """Return the customers of each route, in the order of the visits."""
    drive = model.container["drive"].toDict()
    neighbors = {}
    for (a, b), value in drive.items():
        for _ in range(round(value)):
            neighbors.setdefault(int(a), []).append(int(b))
            neighbors.setdefault(int(b), []).append(int(a))

    routes = []
    while neighbors[0]:
        route, place = [], 0
        while (following := neighbors[place].pop()) != 0:
            neighbors[following].remove(place)
            route.append(following)
            place = following
        neighbors[0].remove(place)
        routes.append(route)
    return routes


def main(name: str = "example") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: distance {model.objective_value:g}")
    for number, route in enumerate(get_routes(model), 1):
        print(f"Route {number}: {' '.join(map(str, route))}")


if __name__ == "__main__":
    main(*sys.argv[1:])
