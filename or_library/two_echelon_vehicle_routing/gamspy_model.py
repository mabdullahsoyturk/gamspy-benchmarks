"""Two-echelon vehicle routing: deliver goods from a depot through satellites."""

import sys

import gamspy as gp

from or_library.two_echelon_vehicle_routing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(
        m,
        "i",
        records=range(1 + data.satellites + len(data.demand)),
        description="places",
    )
    j = gp.Alias(m, "j", i)
    satellite = gp.Set(
        m,
        "satellite",
        domain=i,
        records=range(1, data.satellites + 1),
        description="where vans load goods",
    )
    s = gp.Alias(m, "s", satellite)
    customer = gp.Set(m, "customer", domain=i, records=data.demand["place"])
    truck = gp.Set(m, "truck", records=range(1, data.trucks + 1))
    truck_road = gp.Set(
        m,
        "truck_road",
        domain=[i, j],
        description="ways between the depot and the satellites, in both directions",
    )
    truck_road[i, j] = (
        (i.val <= data.satellites) & (j.val <= data.satellites) & (i.val != j.val)
    )
    van_road = gp.Set(
        m,
        "van_road",
        domain=[i, j],
        description="ways between satellites and customers, in one direction",
    )
    van_road[i, j] = (i.val >= 1) & (j.val > data.satellites) & (i.val < j.val)

    # Parameters
    demand = gp.Parameter(m, "demand", domain=i, records=data.demand)
    distance = gp.Parameter(m, "distance", domain=[i, j], records=data.distance)

    # Variables
    truck_drive = gp.Variable(
        m,
        "truck_drive",
        type="binary",
        domain=[truck, i, j],
        description="1 if this truck drives from i to j",
    )
    truck_load = gp.Variable(
        m,
        "truck_load",
        type="positive",
        domain=[truck, i, j],
        description="goods in the truck on the way from i to j",
    )
    unload = gp.Variable(
        m,
        "unload",
        type="positive",
        domain=[truck, i],
        description="goods that the truck brings to satellite i",
    )
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[i, s],
        description="1 if customer i gets the goods from satellite s",
    )
    van_drive = gp.Variable(
        m,
        "van_drive",
        type="integer",
        domain=[i, j],
        description="how often a van drives between i and j",
    )
    van_drive.up[van_road] = 1
    # A route with one customer goes there and back on the same road.
    van_drive.up[satellite, j] = 2
    routes = gp.Variable(
        m,
        "routes",
        type="integer",
        domain=i,
        description="number of van routes from satellite i",
    )
    flow = gp.Variable(
        m,
        "flow",
        domain=[i, j],
        description="flow of goods from i to j, negative from j to i",
    )

    # Equations for the trucks
    truck_visit = gp.Equation(
        m,
        "truck_visit",
        domain=[truck, i],
        description="a truck comes to each place at most once",
    )
    truck_visit[truck, i].where[i.val <= data.satellites] = (
        gp.Sum(truck_road[i, j], truck_drive[truck, i, j]) <= 1
    )
    truck_leave = gp.Equation(
        m,
        "truck_leave",
        domain=[truck, i],
        description="a truck leaves each place that it comes to",
    )
    truck_leave[truck, i].where[i.val <= data.satellites] = gp.Sum(
        truck_road[i, j], truck_drive[truck, i, j]
    ) == gp.Sum(truck_road[j, i], truck_drive[truck, j, i])
    truck_unload = gp.Equation(
        m,
        "truck_unload",
        domain=[truck, i],
        description="a truck unloads what it doesn't take along",
    )
    truck_unload[truck, satellite[i]] = (
        gp.Sum(truck_road[j, i], truck_load[truck, j, i])
        - gp.Sum(truck_road[i, j], truck_load[truck, i, j])
        == unload[truck, i]
    )
    limit_truck_load = gp.Equation(m, "limit_truck_load", domain=[truck, i, j])
    limit_truck_load[truck, truck_road[i, j]] = (
        truck_load[truck, i, j] <= data.truck_capacity * truck_drive[truck, i, j]
    )

    # Equation for the satellites
    supply = gp.Equation(
        m,
        "supply",
        domain=s,
        description="trucks bring what the customers of the satellite need",
    )
    supply[s] = gp.Sum(truck, unload[truck, s]) == gp.Sum(
        customer[i], demand[i] * assign[i, s]
    )

    # Equations for the vans
    assign_once = gp.Equation(
        m, "assign_once", domain=i, description="each customer has one satellite"
    )
    assign_once[customer[i]] = gp.Sum(s, assign[i, s]) == 1
    van_visit = gp.Equation(
        m,
        "van_visit",
        domain=i,
        description="a van comes to each customer and leaves",
    )
    van_visit[customer[i]] = (
        gp.Sum(van_road[i, j], van_drive[i, j])
        + gp.Sum(van_road[j, i], van_drive[j, i])
        == 2
    )
    count_routes = gp.Equation(
        m,
        "count_routes",
        domain=i,
        description="each van route leaves the satellite and returns",
    )
    count_routes[satellite[i]] = (
        gp.Sum(van_road[i, j], van_drive[i, j]) == 2 * routes[i]
    )
    limit_vans = gp.Equation(m, "limit_vans")
    limit_vans[...] = gp.Sum(satellite, routes[satellite]) <= data.vans
    same_satellite = gp.Equation(
        m,
        "same_satellite",
        domain=[i, j, s],
        description="customers on the same route have the same satellite",
    )
    same_satellite[van_road[i, j], s].where[customer[i]] = (
        van_drive[i, j] + assign[i, s] - assign[j, s] <= 1
    )
    own_satellite = gp.Equation(
        m,
        "own_satellite",
        domain=[s, j],
        description="the first and last customers of a route belong to its satellite",
    )
    own_satellite[s, customer[j]] = van_drive[s, j] <= 2 * assign[j, s]
    # Goods flow from the satellite into both ends of a van route. Each end gets at most
    # the capacity, and each customer takes twice the demand. So the demand on a route
    # fits into a van. A circle without a satellite gets no goods.
    deliver = gp.Equation(m, "deliver", domain=i)
    deliver[customer[i]] = (
        gp.Sum(van_road[j, i], flow[j, i]) - gp.Sum(van_road[i, j], flow[i, j])
        == 2 * demand[i]
    )
    limit_flow = gp.Equation(
        m,
        "limit_flow",
        domain=[i, j],
        description="the flow after i is what i leaves, on roads that a van drives",
    )
    limit_flow[van_road[i, j]] = (
        flow[i, j] <= (data.van_capacity - 2 * demand[i]) * van_drive[i, j]
    )
    limit_flow_back = gp.Equation(m, "limit_flow_back", domain=[i, j])
    limit_flow_back[van_road[i, j]] = (
        -flow[i, j] <= (data.van_capacity - 2 * demand[j]) * van_drive[i, j]
    )

    return gp.Model(
        m,
        "two_echelon_vehicle_routing",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(
            (truck, truck_road[i, j]), distance[i, j] * truck_drive[truck, i, j]
        )
        + gp.Sum(van_road[i, j], distance[i, j] * van_drive[i, j]),
    )


def get_deliveries(model: gp.Model) -> list[dict[int, float]]:
    """Return the satellites on each truck route, in order, and the goods for each."""
    unload = model.container["unload"].toDict()
    drives = model.container["truck_drive"].toDict()
    following = {(t, i): j for (t, i, j), value in drives.items() if value > 0.5}
    deliveries = []
    for truck in model.container["truck"].toList():
        delivery = {}
        place = following.get((truck, "0"), "0")
        while place != "0":
            delivery[int(place)] = unload[truck, place]
            place = following[truck, place]
        if delivery:
            deliveries.append(delivery)
    return deliveries


def get_routes(model: gp.Model) -> list[tuple[int, list[int]]]:
    """Return the satellite and the customers of each van route, in order."""
    satellites = {int(s) for s in model.container["satellite"].toList()}
    left = []
    for (i, j), times in model.container["van_drive"].toDict().items():
        left += [{int(i), int(j)}] * round(times)
    routes = []
    while road := next((road for road in left if road & satellites), None):
        (satellite,) = road & satellites
        place = satellite
        route = []
        while road:
            left.remove(road)
            (place,) = road - {place}
            if place == satellite:
                break
            route.append(place)
            road = next((road for road in left if place in road), None)
        routes.append((satellite, route))
    return routes


def main(name: str = "E-n13-k4-4") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total distance {model.objective_value:.2f}")
    for delivery in get_deliveries(model):
        # A truck can pass a satellite without unloading, if this isn't a detour.
        stops = [
            f"{goods:.0f} to satellite {satellite}"
            for satellite, goods in delivery.items()
            if round(goods) > 0
        ]
        print("Truck:", ", ".join(stops))
    for satellite, route in get_routes(model):
        print(f"Van from satellite {satellite}:", ", ".join(map(str, route)))


if __name__ == "__main__":
    main(*sys.argv[1:])
