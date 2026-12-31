"""Fixed areas: divide the customers into areas, and drive one short tour in each."""

import sys

import gamspy as gp

from or_library.fixed_areas.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    places = data.places

    # Sets
    i = gp.Set(m, "i", records=places["place"], description="places")
    j = gp.Alias(m, "j", i)
    customer = gp.Set(m, "customer", domain=i, description="all places but the depot")
    customer[i] = i.val > 0
    d = gp.Set(m, "d", records=range(1, data.days + 1), description="days")
    a = gp.Set(m, "a", records=range(1, data.vehicles + 1), description="areas")

    # Parameters
    demand = gp.Parameter(m, "demand", domain=[i, d], records=data.demand)
    x = gp.Parameter(m, "x", domain=i, records=places[["place", "x"]])
    y = gp.Parameter(m, "y", domain=i, records=places[["place", "y"]])
    distance = gp.Parameter(m, "distance", domain=[i, j])
    distance[i, j] = gp.math.sqrt(gp.math.sqr(x[i] - x[j]) + gp.math.sqr(y[i] - y[j]))

    active = gp.Set(
        m,
        "active",
        domain=[i, d],
        description="customer i has a demand on day d",
    )
    active[i, d] = demand[i, d] > 0
    road = gp.Set(
        m,
        "road",
        domain=[i, j, d],
        description="pairs of places, once, that can follow each other on day d",
    )
    road[i, j, d] = (
        (i.val < j.val)
        & (active[i, d] | (i.val == 0))
        & active[j, d]
        & (demand[i, d] + demand[j, d] <= data.capacity)
    )

    # Variables
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[i, a],
        description="1 if customer i is in area a",
    )
    # The areas are interchangeable. So customer 1 is in area 1, customer 2 in area 1 or
    # 2, and so on.
    assign.fx[customer[i], a].where[i.val < a.val] = 0
    drive = gp.Variable(
        m,
        "drive",
        type="integer",
        domain=[i, j, d],
        description="how often a vehicle drives between i and j on day d",
    )
    drive.up[road] = 1
    # A tour with one customer goes there and back on the same road.
    drive.up["0", j, d] = 2
    tours = gp.Variable(
        m, "tours", type="integer", domain=d, description="number of tours on day d"
    )
    flow = gp.Variable(
        m,
        "flow",
        domain=[i, j, d],
        description="flow of goods from i to j on day d, negative from j to i",
    )

    # Equations
    assign_once = gp.Equation(m, "assign_once", domain=i)
    assign_once[customer[i]] = gp.Sum(a, assign[i, a]) == 1
    limit_area = gp.Equation(
        m,
        "limit_area",
        domain=[a, d],
        description="one vehicle can carry the demand of an area on each day",
    )
    limit_area[a, d] = (
        gp.Sum(active[i, d], demand[i, d] * assign[i, a]) <= data.capacity
    )
    same_area = gp.Equation(
        m,
        "same_area",
        domain=[i, j, d, a],
        description="customers on the same tour are in the same area",
    )
    same_area[road[i, j, d], a].where[customer[i]] = (
        drive[i, j, d] + assign[i, a] - assign[j, a] <= 1
    )
    visit = gp.Equation(
        m,
        "visit",
        domain=[i, d],
        description="a vehicle comes to each customer with a demand and leaves",
    )
    visit[active[i, d]] = (
        gp.Sum(road[i, j, d], drive[i, j, d]) + gp.Sum(road[j, i, d], drive[j, i, d])
        == 2
    )
    count_tours = gp.Equation(
        m,
        "count_tours",
        domain=d,
        description="each tour leaves the depot and returns",
    )
    count_tours[d] = gp.Sum(road["0", j, d], drive["0", j, d]) == 2 * tours[d]
    # Goods flow from the depot into both ends of a tour, and each customer takes twice
    # the demand. A circle without the depot gets no goods, so it isn't possible.
    deliver = gp.Equation(m, "deliver", domain=[i, d])
    deliver[active[i, d]] = (
        gp.Sum(road[j, i, d], flow[j, i, d]) - gp.Sum(road[i, j, d], flow[i, j, d])
        == 2 * demand[i, d]
    )
    limit_flow = gp.Equation(
        m,
        "limit_flow",
        domain=[i, j, d],
        description="the flow after i is what i leaves, on roads that a vehicle drives",
    )
    limit_flow[road[i, j, d]] = (
        flow[i, j, d] <= (data.capacity - 2 * demand[i, d]) * drive[i, j, d]
    )
    limit_flow_back = gp.Equation(m, "limit_flow_back", domain=[i, j, d])
    limit_flow_back[road[i, j, d]] = (
        -flow[i, j, d] <= (data.capacity - 2 * demand[j, d]) * drive[i, j, d]
    )

    return gp.Model(
        m,
        "fixed_areas",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(road[i, j, d], distance[i, j] * drive[i, j, d]) / data.days,
    )


def get_areas(model: gp.Model) -> list[list[int]]:
    """Return the customers in each area that isn't empty."""
    areas = {}
    for (i, a), value in model.container["assign"].toDict().items():
        if value > 0.5:
            areas.setdefault(a, []).append(int(i))
    return list(areas.values())


def get_tours(model: gp.Model) -> dict[int, list[list[int]]]:
    """Return the customers on each tour of each day, in order."""
    roads = {int(day): [] for day in model.container["d"].toList()}
    for (i, j, day), times in model.container["drive"].toDict().items():
        roads[int(day)] += [{int(i), int(j)}] * round(times)
    tours = {}
    for day, left in roads.items():
        tours[day] = []
        while road := next((road for road in left if 0 in road), None):
            tour = [0]
            while road:
                left.remove(road)
                (place,) = road - {tour[-1]}
                tour.append(place)
                road = next((r for r in left if place in r), None) if place else None
            tours[day].append(tour[1:-1])
    return tours


def main(name: str = "area1-25-5") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: average distance for each day {model.objective_value:.2f}")
    for number, area in enumerate(get_areas(model), start=1):
        print(f"Area {number}:", ", ".join(map(str, area)))
    for day, tours in get_tours(model).items():
        print(f"Day {day}:", "; ".join(", ".join(map(str, tour)) for tour in tours))


if __name__ == "__main__":
    main(*sys.argv[1:])
