"""Fixed routes: find short routes that vehicles can drive unchanged on several days."""

import sys

import gamspy as gp

from or_library.fixed_routes.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(
        m, "i", records=[0, *data.demand["place"].unique()], description="places"
    )
    j = gp.Alias(m, "j", i)
    customer = gp.Set(m, "customer", domain=i, description="all places but the depot")
    customer[i] = i.val > 0
    d = gp.Set(m, "d", records=data.demand["day"].unique(), description="days")

    # Parameters
    demand = gp.Parameter(m, "demand", domain=[i, d], records=data.demand)
    distance = gp.Parameter(m, "distance", domain=[i, j], records=data.distance)

    road = gp.Set(
        m,
        "road",
        domain=[i, j],
        description="pairs of places, once, whose demands fit together on each day",
    )
    road[i, j] = (i.val < j.val) & (
        gp.Smax(d, demand[i, d] + demand[j, d]) <= data.capacity
    )

    # Variables
    drive = gp.Variable(
        m,
        "drive",
        type="integer",
        domain=[i, j],
        description="how often a vehicle drives between i and j on each day",
    )
    drive.up[road] = 1
    # A route with one customer goes there and back on the same road.
    drive.up["0", j] = 2
    routes = gp.Variable(m, "routes", type="integer", description="number of routes")
    flow = gp.Variable(
        m,
        "flow",
        domain=[i, j, d],
        description="flow of goods from i to j on day d, negative from j to i",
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
    # Goods flow from the depot into both ends of a route. Each end gets at most the
    # capacity, and each customer takes twice the demand. So the demand on a route fits
    # into a vehicle. A circle without the depot gets no goods.
    deliver = gp.Equation(m, "deliver", domain=[i, d])
    deliver[customer[i], d] = (
        gp.Sum(road[j, i], flow[j, i, d]) - gp.Sum(road[i, j], flow[i, j, d])
        == 2 * demand[i, d]
    )
    limit_flow = gp.Equation(
        m,
        "limit_flow",
        domain=[i, j, d],
        description="the flow after i is what i leaves, on roads that a vehicle drives",
    )
    limit_flow[road[i, j], d] = (
        flow[i, j, d] <= (data.capacity - 2 * demand[i, d]) * drive[i, j]
    )
    limit_flow_back = gp.Equation(m, "limit_flow_back", domain=[i, j, d])
    limit_flow_back[road[i, j], d] = (
        -flow[i, j, d] <= (data.capacity - 2 * demand[j, d]) * drive[i, j]
    )

    return gp.Model(
        m,
        "fixed_routes",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(road[i, j], distance[i, j] * drive[i, j]),
    )


def get_routes(model: gp.Model) -> list[list[int]]:
    """Return the customers on each route, in order."""
    left = []
    for (i, j), times in model.container["drive"].toDict().items():
        left += [{int(i), int(j)}] * round(times)
    routes = []
    while road := next((road for road in left if 0 in road), None):
        route = [0]
        while road:
            left.remove(road)
            (place,) = road - {route[-1]}
            route.append(place)
            road = next((r for r in left if place in r), None) if place else None
        routes.append(route[1:-1])
    return routes


def main(name: str = "fixed2") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: distance on each day {model.objective_value:.2f}")
    for number, route in enumerate(get_routes(model), start=1):
        print(f"Route {number}:", ", ".join(map(str, route)))


if __name__ == "__main__":
    main(*sys.argv[1:])
