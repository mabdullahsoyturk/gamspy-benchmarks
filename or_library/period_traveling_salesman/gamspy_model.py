"""Period traveling salesman: choose the days for each customer and a tour for each day.

The model starts without any constraint against subtours, which are separate round trips
that don't pass the depot. We solve it, forbid the subtours in the solution, and repeat
until there is only one tour on each day.
"""

import sys
import warnings

import gamspy as gp
from gamspy.exceptions import EmptyEquationWarning

from or_library.period_traveling_salesman.data_loader import Data, load
from or_library.period_vehicle_routing.data_loader import find_fixed_plan


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    places = data.places

    # Sets
    i = gp.Set(m, "i", records=places["place"], description="places")
    j = gp.Alias(m, "j", i)
    k = gp.Alias(m, "k", i)
    customer = gp.Set(m, "customer", domain=i, description="all places but the depot")
    customer[i] = i.val > 0
    d = gp.Set(m, "d", records=range(1, data.days + 1), description="days")
    p = gp.Set(m, "p", records=data.plans["plan"].unique(), description="plans")
    allowed = gp.Set(m, "allowed", domain=[i, p], records=data.allowed)
    visit_day = gp.Set(
        m,
        "visit_day",
        domain=[p, d],
        records=data.plans,
        description="plan p has a visit on day d",
    )
    road = gp.Set(
        m, "road", domain=[i, j], description="each pair of different places, once"
    )
    road[i, j] = i.val < j.val
    subtour = gp.Set(m, "subtour", description="subtours found so far")
    inside = gp.Set(
        m, "inside", domain=[subtour, i], description="customer i is in this subtour"
    )

    # Parameters
    x = gp.Parameter(m, "x", domain=i, records=places[["place", "x"]])
    y = gp.Parameter(m, "y", domain=i, records=places[["place", "y"]])
    distance = gp.Parameter(m, "distance", domain=[i, j])
    distance[road[i, j]] = gp.math.sqrt(
        gp.math.sqr(x[i] - x[j]) + gp.math.sqr(y[i] - y[j])
    )

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[i, p],
        description="1 if customer i gets plan p",
    )
    visit = gp.Variable(
        m,
        "visit",
        domain=[i, d],
        description="1 if customer i has a visit on day d, otherwise 0",
    )
    drive = gp.Variable(
        m,
        "drive",
        type="integer",
        domain=[i, j, d],
        description="how often the tour of day d goes between i and j",
    )
    drive.up[road, d] = 1
    # A tour with one customer goes there and back on the same road.
    drive.up["0", j, d] = 2
    # If all plans can be shifted by some days, so can the best tours. So one customer
    # can get a fixed plan.
    if fixed := find_fixed_plan(data.days, data.plans, data.allowed):
        choose.fx[fixed] = 1

    # Equations
    choose_plan = gp.Equation(m, "choose_plan", domain=i)
    choose_plan[customer[i]] = gp.Sum(allowed[i, p], choose[i, p]) == 1
    set_visit = gp.Equation(
        m, "set_visit", domain=[i, d], description="the plan decides the days"
    )
    set_visit[customer[i], d] = visit[i, d] == gp.Sum(
        p.where[allowed[i, p] & visit_day[p, d]], choose[i, p]
    )
    enter_leave = gp.Equation(
        m,
        "enter_leave",
        domain=[i, d],
        description="the tour comes to each customer of the day and leaves",
    )
    enter_leave[customer[i], d] = (
        gp.Sum(road[i, j], drive[i, j, d]) + gp.Sum(road[j, i], drive[j, i, d])
        == 2 * visit[i, d]
    )
    start = gp.Equation(
        m,
        "start",
        domain=d,
        description="one tour on each day leaves the depot and returns",
    )
    start[d] = gp.Sum(road["0", j], drive["0", j, d]) == 2
    # The next two follow from enter_leave, because drive is 0 or 1 on these roads. But
    # they help the solver.
    need_start = gp.Equation(
        m,
        "need_start",
        domain=[i, j, d],
        description="a road is only used if there is a visit at its start",
    )
    need_start[road[i, j], d].where[customer[i]] = drive[i, j, d] <= visit[i, d]
    need_end = gp.Equation(m, "need_end", domain=[i, j, d])
    need_end[road[i, j], d].where[customer[i]] = drive[i, j, d] <= visit[j, d]
    break_subtour = gp.Equation(
        m,
        "break_subtour",
        domain=[subtour, k, d],
        description="if k has a visit, these places can't form a round trip",
    )
    break_subtour[subtour, k, d].where[inside[subtour, k]] = (
        gp.Sum(
            road[i, j].where[inside[subtour, i] & inside[subtour, j]], drive[i, j, d]
        )
        <= gp.Sum(inside[subtour, i], visit[i, d]) - visit[k, d]
    )

    return gp.Model(
        m,
        "period_traveling_salesman",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum((road[i, j], d), distance[i, j] * drive[i, j, d]),
    )


def solve(model: gp.Model) -> dict[int, list[int]]:
    """Solve until there is only one tour on each day, and return these tours."""
    while True:
        with warnings.catch_warnings():
            # In the first round there are no subtours, so break_subtour is empty.
            warnings.simplefilter("ignore", EmptyEquationWarning)
            # A zero gap makes the solver prove the exact optimum.
            model.solve(options=gp.Options(relative_optimality_gap=0))
        if model.status != gp.ModelStatus.OptimalGlobal:
            raise RuntimeError(f"Not solved to optimality: {model.status.name}")
        tours, subtours = get_tours(model)
        if not subtours:
            return tours
        forbid(model, subtours)


def get_tours(model: gp.Model) -> tuple[dict[int, list[int]], list[list[int]]]:
    """Return the customers of each day's tour, in order, and all subtours."""
    roads = {int(day): [] for day in model.container["d"].toList()}
    for (i, j, day), times in model.container["drive"].toDict().items():
        roads[int(day)] += [{int(i), int(j)}] * round(times)
    tours = {}
    subtours = []
    for day, left in roads.items():
        tours[day] = follow(left, 0)[1:]
        while left:
            subtours.append(follow(left, min(left[0])))
    return tours, subtours


def follow(left: list[set[int]], start: int) -> list[int]:
    """Follow the roads from a place until they return, and remove them."""
    trip = [start]
    while road := next((road for road in left if trip[-1] in road), None):
        left.remove(road)
        (place,) = road - {trip[-1]}
        if place == start:
            break
        trip.append(place)
    return trip


def forbid(model: gp.Model, subtours: list[list[int]]) -> None:
    """Add subtours to the model. They are forbidden on every day."""
    inside = model.container["inside"]
    known = {}
    for number, place in inside.toList():
        known.setdefault(number, set()).add(int(place))
    # The same subtour can appear on several days.
    found = {frozenset(subtour) for subtour in [*known.values(), *subtours]}
    model.container["subtour"].setRecords(range(len(found)))
    inside.setRecords(
        [(number, place) for number, subtour in enumerate(found) for place in subtour]
    )


def main(name: str = "example") -> None:
    model = build_model(load(name))
    tours = solve(model)

    print(f"{name}: total distance {model.objective_value:.2f}")
    for day, tour in tours.items():
        print(f"Day {day}:", ", ".join(map(str, tour)))


if __name__ == "__main__":
    main(*sys.argv[1:])
