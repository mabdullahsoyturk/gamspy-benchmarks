"""Traveling salesman with neighborhoods: visit one point in each ellipse.

The model starts without any constraint against subtours, which are separate round
trips. We solve it, forbid the subtours in the solution, and repeat until there is only
one tour.
"""

import sys
import warnings

import gamspy as gp
import pandas as pd
from gamspy.exceptions import EmptyEquationWarning

from minlplib.tsp_with_neighborhoods.data_loader import load


def build_model(ellipses: pd.DataFrame) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=ellipses.index, description="places")
    j = gp.Alias(m, "j", i)
    d = gp.Set(m, "d", records=["x", "y"], description="directions")
    road = gp.Set(
        m, "road", domain=[i, j], description="each pair of different places, once"
    )
    road[i, j] = gp.Ord(i) < gp.Ord(j)
    subtour = gp.Set(m, "subtour", description="subtours found so far")
    inside = gp.Set(
        m, "inside", domain=[subtour, i], description="places in the subtour"
    )

    # Parameters
    def of_place(name: str) -> gp.Parameter:
        columns = ellipses[[f"{name}_x", f"{name}_y"]].set_axis(["x", "y"], axis=1)
        return gp.Parameter(m, name, domain=[i, d], records=columns, uels_on_axes=True)

    center, radius = of_place("center"), of_place("radius")
    between = gp.math.abs(center[i, d] - center[j, d])
    both = radius[i, d] + radius[j, d]
    shortest = gp.Parameter(
        m, "shortest", domain=[i, j], description="no way between them is shorter"
    )
    shortest[road[i, j]] = gp.math.sqrt(
        gp.Sum(d, gp.math.sqr(gp.math.Max(between - both, 0)))
    )
    longest = gp.Parameter(
        m, "longest", domain=[i, j], description="no way between them is longer"
    )
    longest[road[i, j]] = gp.math.sqrt(gp.Sum(d, gp.math.sqr(between + both)))

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[i, j],
        description="1 if the tour goes between i and j",
    )
    point = gp.Variable(m, "point", domain=[i, d], description="that is visited")
    point.lo[i, d] = center[i, d] - radius[i, d]
    point.up[i, d] = center[i, d] + radius[i, d]
    length = gp.Variable(
        m,
        "length",
        type="positive",
        domain=[i, j],
        description="of the way between i and j, or 0 if it isn't used",
    )
    distance = gp.Variable(
        m,
        "distance",
        type="positive",
        domain=[i, j],
        description="between the points, or more if the way isn't used",
    )

    # Equations
    stay_inside = gp.Equation(m, "stay_inside", domain=i, description="of the ellipse")
    stay_inside[i] = (
        gp.Sum(d, gp.math.sqr((point[i, d] - center[i, d]) / radius[i, d])) <= 1
    )
    enter_leave = gp.Equation(
        m,
        "enter_leave",
        domain=i,
        description="the tour comes to each place and leaves",
    )
    enter_leave[i] = gp.Sum(road[i, j], use[i, j]) + gp.Sum(road[j, i], use[j, i]) == 2
    no_subtour = gp.Equation(
        m, "no_subtour", domain=subtour, description="the tour leaves these places"
    )
    no_subtour[subtour] = (
        gp.Sum(road[i, j].where[inside[subtour, i] & inside[subtour, j]], use[i, j])
        <= gp.Sum(inside[subtour, i], 1) - 1
    )

    measure = gp.Equation(m, "measure", domain=[i, j], description="the distance")
    measure[road[i, j]] = gp.Sum(
        d, gp.math.sqr(point[i, d] - point[j, d])
    ) <= gp.math.sqr(distance[i, j])
    count_used = gp.Equation(
        m, "count_used", domain=[i, j], description="the way has its full length"
    )
    count_used[road[i, j]] = length[i, j] >= distance[i, j] - longest[i, j] * (
        1 - use[i, j]
    )
    at_least = gp.Equation(m, "at_least", domain=[i, j], description="helps the solver")
    at_least[road[i, j]] = length[i, j] >= shortest[i, j] * use[i, j]

    return gp.Model(
        m,
        "tsp_with_neighborhoods",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(road, length[road]),
    )


def find_tours(model: gp.Model) -> list[list[str]]:
    """Follow the used roads, and return the places of each round trip."""
    use = model.container["use"].toDict()
    neighbors = {}
    for (first, second), value in use.items():
        if value > 0.5:
            neighbors.setdefault(first, []).append(second)
            neighbors.setdefault(second, []).append(first)
    tours = []
    left = set(neighbors)
    while left:
        tour = [min(left, key=int)]
        while tour[-1] in left:
            left.remove(tour[-1])
            tour += [place for place in neighbors[tour[-1]] if place in left][:1]
        tours.append(tour)
    return tours


def solve(model: gp.Model) -> list[str]:
    """Solve until there is only one tour, and return it."""
    m = model.container
    records = []
    count = 0
    while True:
        with warnings.catch_warnings():
            # There are no subtours yet in the first round.
            warnings.simplefilter("ignore", EmptyEquationWarning)
            model.solve(
                solver="CPLEX",
                options=gp.Options(relative_optimality_gap=0, threads=4),
            )
        if model.status not in (
            gp.ModelStatus.OptimalGlobal,
            gp.ModelStatus.Integer,
        ):
            return []
        tours = find_tours(model)
        if len(tours) == 1:
            return tours[0]
        for tour in tours:
            count += 1
            records += [(count, place) for place in tour]
        m["subtour"].setRecords(range(1, count + 1))
        m["inside"].setRecords(records)


def main() -> None:
    model = build_model(load(*sys.argv[1:]))
    tour = solve(model)

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No optimal solution found: {model.status.name}")

    print(f"Length: {model.objective_value:.3f}")
    points = model.container["point"].toDict()
    for place in tour:
        print(f"{place}: ({points[place, 'x']:.2f}, {points[place, 'y']:.2f})")


if __name__ == "__main__":
    main()
