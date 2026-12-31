"""Give each truck a door of a cross-dock so that the goods travel the least."""

import sys

import gamspy as gp

from minlplib.cross_dock_door_assignment.data_loader import Data, load

TIME_LIMIT = 1800


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.goods.index, description="origins")
    j = gp.Set(m, "j", records=data.goods.columns, description="destinations")
    a = gp.Set(m, "a", records=data.distance.index, description="strip doors")
    b = gp.Set(m, "b", records=data.distance.columns, description="stack doors")

    # Parameters
    goods = gp.Parameter(
        m,
        "goods",
        domain=[i, j],
        records=data.goods.stack().reset_index(),
        description="from an origin to a destination",
    )
    distance = gp.Parameter(
        m,
        "distance",
        domain=[a, b],
        records=data.distance.stack().reset_index(),
        description="between two doors",
    )
    strip_capacity = gp.Parameter(
        m,
        "strip_capacity",
        domain=a,
        records=data.strip_capacity.reset_index(),
        description="goods that a strip door can handle",
    )
    stack_capacity = gp.Parameter(
        m,
        "stack_capacity",
        domain=b,
        records=data.stack_capacity.reset_index(),
        description="goods that a stack door can handle",
    )
    trip = gp.Set(m, "trip", domain=[i, j], description="there are goods to move")
    trip[i, j] = goods[i, j] > 0

    # Variables
    arrive = gp.Variable(
        m, "arrive", type="binary", domain=[i, a], description="origin uses strip door"
    )
    depart = gp.Variable(
        m,
        "depart",
        type="binary",
        domain=[j, b],
        description="destination uses stack door",
    )
    both = gp.Variable(
        m,
        "both",
        type="positive",
        domain=[i, j, a, b],
        description="goods from i to j go from door a to door b",
    )

    # Equations
    one_strip = gp.Equation(m, "one_strip", domain=i, description="door of an origin")
    one_strip[i] = gp.Sum(a, arrive[i, a]) == 1
    one_stack = gp.Equation(
        m, "one_stack", domain=j, description="door of a destination"
    )
    one_stack[j] = gp.Sum(b, depart[j, b]) == 1
    fit_strip = gp.Equation(m, "fit_strip", domain=a, description="capacity of a door")
    fit_strip[a] = gp.Sum([i, j], goods[i, j] * arrive[i, a]) <= strip_capacity[a]
    fit_stack = gp.Equation(m, "fit_stack", domain=b, description="capacity of a door")
    fit_stack[b] = gp.Sum([i, j], goods[i, j] * depart[j, b]) <= stack_capacity[b]
    from_strip = gp.Equation(
        m, "from_strip", domain=[i, j, a], description="goods come from this door"
    )
    from_strip[trip[i, j], a] = gp.Sum(b, both[i, j, a, b]) == arrive[i, a]
    to_stack = gp.Equation(
        m, "to_stack", domain=[i, j, b], description="goods go to this door"
    )
    to_stack[trip[i, j], b] = gp.Sum(a, both[i, j, a, b]) == depart[j, b]

    # Objective
    return gp.Model(
        m,
        "cross_dock_door_assignment",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(
            [trip[i, j], a, b], goods[i, j] * distance[a, b] * both[i, j, a, b]
        ),
    )


def solve(model: gp.Model) -> None:
    # All costs are integers, so a gap below 1 proves that the solution is optimal.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=TIME_LIMIT
    )
    model.solve(solver="CPLEX", options=options)


def get_doors(model: gp.Model) -> dict[str, str]:
    """Return the door of each origin and each destination."""
    m = model.container
    return {
        truck: door
        for name in ("arrive", "depart")
        for (truck, door), value in m[name].toDict().items()
        if value > 0.5
    }


def main() -> None:
    model = build_model(load(*sys.argv[1:2]))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    cost, bound = model.objective_value, model.objective_estimation
    print(f"Cost: {cost:,.0f}, bound {bound:,.1f}")
    for truck, door in get_doors(model).items():
        print(f"{truck} uses {door}")


if __name__ == "__main__":
    main()
