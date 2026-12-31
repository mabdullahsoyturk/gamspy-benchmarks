"""Find the route that collects the most gold with the fuel in the tank."""

import sys
from itertools import pairwise

import gamspy as gp

from miplib.gold_collection.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    houses = [f"h{number}" for number in range(1, len(data.gold) + 1)]
    first, final = houses[data.start - 1], houses[data.end - 1]

    # Sets
    i = gp.Set(m, "i", records=houses, description="houses")
    j = gp.Alias(m, "j", i)

    # Parameters
    fuel = gp.Parameter(m, "fuel", domain=[i, j], records=data.fuel)
    gold = gp.Parameter(
        m, "gold", domain=i, records=list(zip(houses, data.gold, strict=True))
    )

    # Circles that were found. They are empty at first.
    c = gp.Set(m, "c", description="circles")
    inside = gp.Set(m, "inside", domain=[c, i], description="houses of the circle")

    arc = gp.Set(m, "arc", domain=[i, j], description="roads that a route can use")
    arc[i, j] = (
        ~gp.math.same_as(i, j) & ~gp.math.same_as(i, final) & ~gp.math.same_as(j, first)
    )

    # Variables
    drive = gp.Variable(
        m,
        "drive",
        type="binary",
        domain=[i, j],
        description="1 if the route has this road",
    )

    # Equations
    leave = gp.Equation(m, "leave", description="the route leaves the first house")
    leave[...] = gp.Sum(arc[first, j], drive[first, j]) == 1
    once = gp.Equation(m, "once", domain=j, description="no house twice")
    once[j] = gp.Sum(arc[i, j], drive[i, j]) <= 1
    go_on = gp.Equation(m, "go_on", domain=i, description="the route goes on")
    go_on[i].where[~gp.math.same_as(i, first) & ~gp.math.same_as(i, final)] = gp.Sum(
        arc[j, i], drive[j, i]
    ) == gp.Sum(arc[i, j], drive[i, j])
    enough = gp.Equation(m, "enough", description="fuel in the tank")
    enough[...] = gp.Sum(arc[i, j], fuel[i, j] * drive[i, j]) <= data.tank
    no_return = gp.Equation(
        m, "no_return", domain=[i, j], description="no circles of two houses"
    )
    no_return[i, j].where[(gp.Ord(i) < gp.Ord(j)) & arc[i, j] & arc[j, i]] = (
        drive[i, j] + drive[j, i] <= 1
    )
    # If the route visits house h, it has to leave the houses of the circle.
    h = gp.Alias(m, "h", i)
    no_circle = gp.Equation(
        m, "no_circle", domain=[c, i], description="no separate circles"
    )
    no_circle[inside[c, h]] = gp.Sum(
        arc[i, j].where[inside[c, i] & ~inside[c, j]], drive[i, j]
    ) >= gp.Sum(arc[h, j], drive[h, j])

    return gp.Model(
        m,
        "gold_collection",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        # Among the routes with the most gold, the best one burns the least fuel. The
        # fuel costs less than one piece of gold.
        objective=gold[first]
        + gp.Sum(arc[i, j], gold[j] * drive[i, j])
        - 1 / (data.tank + 1) * gp.Sum(arc[i, j], fuel[i, j] * drive[i, j]),
    )


def get_circles(model: gp.Model) -> list[list[str]]:
    """Return the houses of each circle that is not connected to the route."""
    records = model.container["drive"].records
    chosen = records[records["level"] > 0.5]
    after = dict(chosen[["i", "j"]].itertuples(index=False))
    # The route starts at the only house without a road to it.
    [house] = set(after) - set(after.values())
    while house in after:
        house = after.pop(house)
    circles = []
    while after:
        house, circle = next(iter(after)), []
        while house in after:
            circle.append(house)
            house = after.pop(house)
        circles.append(circle)
    return circles


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    """Solve the model until the best route has no separate circles."""
    options = gp.Options(
        absolute_optimality_gap=1e-6, relative_optimality_gap=0, time_limit=time_limit
    )
    m = model.container
    found: list[list[str]] = []
    while True:
        model.solve(solver="CPLEX", options=options)
        if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
            return
        new = get_circles(model)
        if not new:
            return
        found += new
        m["c"].setRecords([f"c{number}" for number in range(1, len(found) + 1)])
        m["inside"].setRecords(
            [
                (f"c{number}", house)
                for number, circle in enumerate(found, start=1)
                for house in circle
            ]
        )


def get_route(model: gp.Model, data: Data) -> list[int]:
    """Return the numbers of the houses on the route, from the start to the end."""
    records = model.container["drive"].records
    chosen = records[records["level"] > 0.5]
    after = {
        int(one[1:]): int(two[1:])
        for one, two in chosen[["i", "j"]].itertuples(index=False)
    }
    route = [data.start]
    while route[-1] != data.end:
        route.append(after[route[-1]])
    return route


def main(name: str = "mario_n_medium_4") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    route = get_route(model, data)
    used = sum(data.fuel[one - 1, two - 1] for one, two in pairwise(route))
    # The objective is a bit smaller than the gold, because of the fuel.
    print(f"Gold: {sum(data.gold[house - 1] for house in route)}")
    print(f"Upper bound: {model.objective_estimation + 1:.0f}")
    print(f"Fuel: {used} of {data.tank}")
    print(f"Route: {' '.join(map(str, route))}")


if __name__ == "__main__":
    main(*sys.argv[1:])
