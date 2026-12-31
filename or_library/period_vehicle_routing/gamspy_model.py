"""Period vehicle routing: choose visit days and routes for several days."""

import sys

import gamspy as gp

from or_library.period_vehicle_routing.data_loader import Data, find_fixed_plan, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    places = data.places
    capacity = data.capacity

    # Sets
    i = gp.Set(m, "i", records=places["place"], description="places")
    j = gp.Alias(m, "j", i)
    d = gp.Set(m, "d", records=range(1, data.days + 1), description="days")
    p = gp.Set(m, "p", records=data.plans["plan"].unique(), description="plans")
    customer = gp.Set(m, "customer", domain=i, description="all places but the depot")
    customer[i] = i.val > 0
    allowed = gp.Set(
        m,
        "allowed",
        domain=[i, p],
        records=data.allowed,
        description="customer i can have plan p",
    )
    visit_day = gp.Set(
        m,
        "visit_day",
        domain=[p, d],
        records=data.plans,
        description="plan p has a visit on day d",
    )

    # Parameters
    demand = gp.Parameter(
        m,
        "demand",
        domain=i,
        records=places[["place", "demand"]],
        description="demand of customer i on each visit",
    )
    x = gp.Parameter(m, "x", domain=i, records=places[["place", "x"]])
    y = gp.Parameter(m, "y", domain=i, records=places[["place", "y"]])
    distance = gp.Parameter(
        m, "distance", domain=[i, j], description="distance between i and j"
    )
    distance[i, j] = gp.math.sqrt(gp.math.sqr(x[i] - x[j]) + gp.math.sqr(y[i] - y[j]))
    road = gp.Set(
        m,
        "road",
        domain=[i, j],
        description="each pair of places that fit in one vehicle, once",
    )
    road[i, j] = (i.val < j.val) & (demand[i] + demand[j] <= capacity)

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[i, p],
        description="1 if customer i gets plan p",
    )
    # If the days can be shifted, one customer can get its first plan. This leaves out
    # solutions that only differ in the day on which the routes start.
    if fixed := find_fixed_plan(data.days, data.plans, data.allowed):
        choose.fx[fixed] = 1
    drive = gp.Variable(
        m,
        "drive",
        type="integer",
        domain=[i, j, d],
        description="how often a vehicle drives between i and j on day d",
    )
    drive.up[road, d] = 1
    # A route with one customer goes there and back on the same road.
    drive.up["0", j, d] = 2
    routes = gp.Variable(
        m, "routes", type="integer", domain=d, description="number of routes on day d"
    )
    routes.up[d] = data.vehicles
    flow = gp.Variable(
        m,
        "flow",
        domain=[i, j, d],
        description="flow from i to j on day d, negative if it goes from j to i",
    )

    # Equations
    visited = gp.Sum(allowed[i, p].where[visit_day[p, d]], choose[i, p])
    choose_plan = gp.Equation(
        m, "choose_plan", domain=i, description="each customer gets one plan"
    )
    choose_plan[customer[i]] = gp.Sum(allowed[i, p], choose[i, p]) == 1
    visit = gp.Equation(
        m,
        "visit",
        domain=[i, d],
        description="a vehicle comes and goes on each day of the plan",
    )
    visit[customer[i], d] = (
        gp.Sum(road[i, j], drive[i, j, d]) + gp.Sum(road[j, i], drive[j, i, d])
        == 2 * visited
    )
    count_routes = gp.Equation(
        m, "count_routes", domain=d, description="each route leaves and returns"
    )
    count_routes[d] = gp.Sum(road["0", j], drive["0", j, d]) == 2 * routes[d]
    # Goods come from the depot along both ends of a route. Each end can bring as much
    # as a vehicle holds, and each customer takes twice its demand. So the demand on a
    # route is at most the capacity. A circle without the depot gets no goods.
    take = gp.Equation(
        m,
        "take",
        domain=[i, d],
        description="a customer takes twice its demand from the flow",
    )
    take[customer[i], d] = (
        gp.Sum(road[j, i], flow[j, i, d]) - gp.Sum(road[i, j], flow[i, j, d])
        == 2 * demand[i] * visited
    )
    limit_flow = gp.Equation(
        m,
        "limit_flow",
        domain=[i, j, d],
        description="the flow after i is what is left after i took its goods",
    )
    limit_flow[road[i, j], d] = (
        flow[i, j, d] <= (capacity - 2 * demand[i]) * drive[i, j, d]
    )
    limit_flow_back = gp.Equation(m, "limit_flow_back", domain=[i, j, d])
    limit_flow_back[road[i, j], d] = (
        -flow[i, j, d] <= (capacity - 2 * demand[j]) * drive[i, j, d]
    )

    return gp.Model(
        m,
        "period_vehicle_routing",
        equations=[
            choose_plan,
            visit,
            count_routes,
            take,
            limit_flow,
            limit_flow_back,
        ],
        problem="MIP",
        sense="min",
        objective=gp.Sum([road[i, j], d], distance[i, j] * drive[i, j, d]),
    )


def get_routes(model: gp.Model) -> dict[int, list[list[int]]]:
    """Return the customers on each route, in order, for each day."""
    routes = {int(day): [] for day in model.container["d"].toList()}
    roads = {day: [] for day in routes}
    for (i, j, day), times in model.container["drive"].toDict().items():
        roads[int(day)] += [{int(i), int(j)}] * round(times)
    for day, left in roads.items():
        while first := next((road for road in left if 0 in road), None):
            route = [0]
            road = first
            while road:
                left.remove(road)
                (place,) = road - {route[-1]}
                route.append(place)
                road = next((r for r in left if place in r), None) if place else None
            routes[day].append(route[1:-1])
    return routes


def main(name: str = "example") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total distance {model.objective_value:.2f}")
    for day, routes in get_routes(model).items():
        for route in routes:
            print(f"Day {day}:", ", ".join(map(str, route)))


if __name__ == "__main__":
    main(*sys.argv[1:])
