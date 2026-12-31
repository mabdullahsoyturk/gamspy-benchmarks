"""Safety layout: place units near their safe points and near each other."""

import sys

import gamspy as gp

from minlplib.safety_layout.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.units.index, description="units")
    j = gp.Alias(m, "j", i)
    d = gp.Set(m, "d", records=["x", "y"], description="directions")

    # Parameters
    def of_unit(name: str, columns: list[str], description: str) -> gp.Parameter:
        records = data.units[columns].set_axis(["x", "y"], axis=1)
        return gp.Parameter(
            m,
            name,
            domain=[i, d],
            records=records,
            uels_on_axes=True,
            description=description,
        )

    size = of_unit("size", ["length", "width"], "of the unit")
    safe_point = of_unit("safe_point", ["safe_x", "safe_y"], "best place of the center")
    moving_cost = gp.Parameter(
        m,
        "moving_cost",
        domain=i,
        records=data.units["moving_cost"],
        description="cost for the squared distance to the safe point",
    )
    connection_cost = gp.Parameter(
        m,
        "connection_cost",
        domain=[i, j],
        records=data.connections,
        description="cost for a distance of 1 between two units",
    )

    # Variables
    place = gp.Variable(m, "place", domain=[i, d], description="center of the unit")
    place.lo[i, d] = size[i, d] / 2
    place.up[i, d] = data.area - size[i, d] / 2
    distance = gp.Variable(
        m,
        "distance",
        type="positive",
        domain=[i, j, d],
        description="between two centers in one direction",
    )
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[i, j, d],
        description="1 if the first unit ends before the second one starts",
    )

    # Equations
    pair = gp.Ord(i) < gp.Ord(j)
    right = gp.Equation(m, "right", domain=[i, j, d], description="first one is ahead")
    right[i, j, d].where[pair] = distance[i, j, d] >= place[i, d] - place[j, d]
    left = gp.Equation(m, "left", domain=[i, j, d], description="second one is ahead")
    left[i, j, d].where[pair] = distance[i, j, d] >= place[j, d] - place[i, d]

    # If the first unit isn't before the second one, the area is long enough for the
    # constraint to hold anyway.
    apart = gp.Equation(m, "apart", domain=[i, j, d], description="if one is before")
    apart[i, j, d].where[~i.sameAs(j)] = place[i, d] + size[i, d] / 2 <= (
        place[j, d] - size[j, d] / 2 + data.area * (1 - before[i, j, d])
    )
    no_overlap = gp.Equation(
        m, "no_overlap", domain=[i, j], description="one is before the other"
    )
    no_overlap[i, j].where[pair] = gp.Sum(d, before[i, j, d] + before[j, i, d]) == 1

    # Objective
    to_safe_points = gp.Sum(
        [i, d], moving_cost[i] * gp.math.sqr(place[i, d] - safe_point[i, d])
    )
    connections = gp.Sum([i, j, d], connection_cost[i, j] * distance[i, j, d])
    return gp.Model(
        m,
        "safety_layout",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=connections + to_safe_points,
    )


def solve(model: gp.Model, time_limit: float = 600) -> None:
    options = gp.Options(relative_optimality_gap=0, time_limit=time_limit)
    model.solve(solver="CPLEX", options=options)


def main() -> None:
    model = build_model(load(sys.argv[1] if len(sys.argv) > 1 else "slay05m"))
    solve(model)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:,.2f}")
    place = model.container["place"].pivot()
    print(place.to_string(float_format="{:.2f}".format))


if __name__ == "__main__":
    main()
