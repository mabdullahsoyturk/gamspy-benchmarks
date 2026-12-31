"""Vehicle routing on a sparse feasibility graph: find short routes to all customers."""

import sys

import gamspy as gp

from or_library.vehicle_routing_on_a_sparse_feasibility_graph.data_loader import (
    Data,
    load,
)


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    places = data.places

    # Sets
    i = gp.Set(m, "i", records=places["place"], description="places")
    j = gp.Alias(m, "j", i)
    customer = gp.Set(m, "customer", domain=i, description="all places but the depot")
    customer[i] = i.val > 0
    road = gp.Set(
        m,
        "road",
        domain=[i, j],
        records=data.roads,
        description="each pair of places that can follow each other, once",
    )

    # Parameters
    allowance = gp.Parameter(
        m,
        "allowance",
        domain=i,
        records=places[["place", "allowance"]],
        description="length that a stop at customer i counts for",
    )
    x = gp.Parameter(m, "x", domain=i, records=places[["place", "x"]])
    y = gp.Parameter(m, "y", domain=i, records=places[["place", "y"]])
    distance = gp.Parameter(
        m, "distance", domain=[i, j], description="distance between i and j"
    )
    distance[i, j] = gp.math.sqrt(gp.math.sqr(x[i] - x[j]) + gp.math.sqr(y[i] - y[j]))

    # Variables
    drive = gp.Variable(
        m,
        "drive",
        type="integer",
        domain=[i, j],
        description="how often a vehicle drives between i and j",
    )
    drive.up[road] = 1
    # A route with one customer goes there and back on the same road.
    drive.up["0", j] = 2
    routes = gp.Variable(m, "routes", type="integer", description="number of routes")
    flow = gp.Variable(
        m,
        "flow",
        domain=[i, j],
        description="flow from i to j in the middle of the road, negative from j to i",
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
    # Fuel flows from the depot into both ends of a route. Each end gets as much as the
    # longest route needs, and everything on the route uses twice its length. So a route
    # is at most as long as allowed. A circle without the depot gets no fuel.
    use = gp.Equation(
        m,
        "use",
        domain=i,
        description="fuel for the stop at i and for half of each road there",
    )
    use[customer[i]] = gp.Sum(road[j, i], flow[j, i]) - gp.Sum(
        road[i, j], flow[i, j]
    ) == (
        2 * allowance[i]
        + gp.Sum(road[i, j], distance[i, j] * drive[i, j])
        + gp.Sum(road[j, i], distance[j, i] * drive[j, i])
    )
    limit_flow = gp.Equation(
        m,
        "limit_flow",
        domain=[i, j],
        description="the flow after i is what is left after the way to i",
    )
    limit_flow[road[i, j]] = flow[i, j] <= drive[i, j] * (
        data.longest - 2 * (distance["0", i] + allowance[i]) - distance[i, j]
    )
    limit_flow_back = gp.Equation(m, "limit_flow_back", domain=[i, j])
    limit_flow_back[road[i, j]] = -flow[i, j] <= drive[i, j] * (
        data.longest - 2 * (distance["0", j] + allowance[j]) - distance[i, j]
    )

    return gp.Model(
        m,
        "sparse_vehicle_routing",
        equations=[visit, count_routes, use, limit_flow, limit_flow_back],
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


def main(name: str = "vrpfeas1") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total distance {model.objective_value:.2f}")
    for number, route in enumerate(get_routes(model), start=1):
        print(f"Route {number}:", ", ".join(map(str, route)))


if __name__ == "__main__":
    main(*sys.argv[1:])
