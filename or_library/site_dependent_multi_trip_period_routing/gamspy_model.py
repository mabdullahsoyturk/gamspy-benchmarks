"""Site-dependent multi-trip period routing: plan visits, vehicles and trips."""

import sys

import gamspy as gp

from or_library.period_vehicle_routing.data_loader import find_fixed_plan
from or_library.site_dependent_multi_trip_period_routing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    places = data.places
    vehicles = data.vehicles

    # Sets
    i = gp.Set(m, "i", records=places["place"], description="places")
    j = gp.Alias(m, "j", i)
    v = gp.Set(m, "v", records=vehicles["vehicle"], description="vehicles")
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
    access = gp.Set(
        m,
        "access",
        domain=[i, v],
        records=data.access,
        description="vehicle v can visit place i",
    )
    access["0", v] = True

    # Parameters
    demand = gp.Parameter(
        m,
        "demand",
        domain=i,
        records=places[["place", "demand"]],
        description="demand of customer i on each visit",
    )
    unload_time = gp.Parameter(
        m,
        "unload_time",
        domain=i,
        records=places[["place", "unload_time"]],
        description="time to unload one unit at customer i",
    )
    capacity = gp.Parameter(
        m,
        "capacity",
        domain=v,
        records=vehicles[["vehicle", "capacity"]],
        description="largest load of vehicle v",
    )
    longest_day = gp.Parameter(
        m,
        "longest_day",
        domain=v,
        records=vehicles[["vehicle", "longest_day"]],
        description="longest time that vehicle v is used on a day",
    )
    cost = gp.Parameter(
        m,
        "cost",
        domain=v,
        records=vehicles[["vehicle", "cost"]],
        description="cost of vehicle v for each unit of distance",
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
        domain=[i, j, v],
        description="each pair of places that vehicle v can visit on one trip, once",
    )
    road[i, j, v] = (
        (i.val < j.val)
        & access[i, v]
        & access[j, v]
        & (demand[i] + demand[j] <= capacity[v])
    )

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[i, p],
        description="1 if customer i gets plan p",
    )
    # If the days can be shifted, one customer can get its first plan. This leaves out
    # solutions that only differ in the day on which the trips start.
    if fixed := find_fixed_plan(data.days, data.plans, data.allowed):
        choose.fx[fixed] = 1
    visit = gp.Variable(
        m,
        "visit",
        type="binary",
        domain=[i, v, d],
        description="1 if vehicle v visits customer i on day d",
    )
    drive = gp.Variable(
        m,
        "drive",
        type="integer",
        domain=[i, j, v, d],
        description="how often vehicle v drives between i and j on day d",
    )
    drive.up[road, d] = 1
    # A trip to one customer goes there and back on the same road.
    drive.up["0", j, v, d] = 2
    trips = gp.Variable(
        m,
        "trips",
        type="integer",
        domain=[v, d],
        description="number of trips of vehicle v on day d",
    )
    flow = gp.Variable(
        m,
        "flow",
        domain=[i, j, v, d],
        description="flow from i to j in vehicle v, negative if it goes from j to i",
    )

    # Equations
    choose_plan = gp.Equation(
        m, "choose_plan", domain=i, description="each customer gets one plan"
    )
    choose_plan[customer[i]] = gp.Sum(allowed[i, p], choose[i, p]) == 1
    choose_vehicle = gp.Equation(
        m,
        "choose_vehicle",
        domain=[i, d],
        description="one vehicle visits a customer on each day of its plan",
    )
    choose_vehicle[customer[i], d] = gp.Sum(access[i, v], visit[i, v, d]) == gp.Sum(
        allowed[i, p].where[visit_day[p, d]], choose[i, p]
    )
    come_and_go = gp.Equation(
        m,
        "come_and_go",
        domain=[i, v, d],
        description="a vehicle comes to its customers and leaves them",
    )
    come_and_go[access[customer[i], v], d] = (
        gp.Sum(road[i, j, v], drive[i, j, v, d])
        + gp.Sum(road[j, i, v], drive[j, i, v, d])
        == 2 * visit[i, v, d]
    )
    count_trips = gp.Equation(
        m,
        "count_trips",
        domain=[v, d],
        description="each trip leaves the depot and returns",
    )
    count_trips[v, d] = gp.Sum(road["0", j, v], drive["0", j, v, d]) == 2 * trips[v, d]
    limit_day = gp.Equation(
        m,
        "limit_day",
        domain=[v, d],
        description="limit the time to drive, load and unload",
    )
    limit_day[v, d] = (
        data.travel_time * gp.Sum(road[i, j, v], distance[i, j] * drive[i, j, v, d])
        + gp.Sum(
            access[customer[i], v],
            (data.load_time + unload_time[i]) * demand[i] * visit[i, v, d],
        )
        <= longest_day[v]
    )
    # Goods come from the depot along both ends of a trip. Each end can bring as much as
    # the vehicle holds, and each customer takes twice its demand. So the demand on a
    # trip is at most the capacity. A circle without the depot gets no goods.
    take = gp.Equation(
        m,
        "take",
        domain=[i, v, d],
        description="a customer takes twice its demand from the flow",
    )
    take[access[customer[i], v], d] = (
        gp.Sum(road[j, i, v], flow[j, i, v, d])
        - gp.Sum(road[i, j, v], flow[i, j, v, d])
        == 2 * demand[i] * visit[i, v, d]
    )
    limit_flow = gp.Equation(
        m,
        "limit_flow",
        domain=[i, j, v, d],
        description="the flow after i is what is left after i took its goods",
    )
    limit_flow[road[i, j, v], d] = (
        flow[i, j, v, d] <= (capacity[v] - 2 * demand[i]) * drive[i, j, v, d]
    )
    limit_flow_back = gp.Equation(m, "limit_flow_back", domain=[i, j, v, d])
    limit_flow_back[road[i, j, v], d] = (
        -flow[i, j, v, d] <= (capacity[v] - 2 * demand[j]) * drive[i, j, v, d]
    )

    return gp.Model(
        m,
        "site_dependent_multi_trip_period_routing",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(
            [road[i, j, v], d], cost[v] * distance[i, j] * drive[i, j, v, d]
        ),
    )


def get_trips(model: gp.Model) -> dict[tuple[int, int], list[list[int]]]:
    """Return the customers on each trip, in order, for each vehicle and day."""
    roads = {}
    for (i, j, vehicle, day), times in model.container["drive"].toDict().items():
        key = int(vehicle), int(day)
        roads.setdefault(key, []).extend([{int(i), int(j)}] * round(times))
    trips = {key: [] for key in sorted(roads)}
    for key, left in roads.items():
        while road := next((road for road in left if 0 in road), None):
            trip = [0]
            while road:
                left.remove(road)
                (place,) = road - {trip[-1]}
                trip.append(place)
                road = next((r for r in left if place in r), None) if place else None
            trips[key].append(trip[1:-1])
    return trips


def main(name: str = "example") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:.2f}")
    for (vehicle, day), trips in get_trips(model).items():
        for trip in trips:
            print(f"Day {day}, vehicle {vehicle}:", ", ".join(map(str, trip)))


if __name__ == "__main__":
    main(*sys.argv[1:])
