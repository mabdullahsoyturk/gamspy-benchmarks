"""Farm layout: place rectangular fields so that the fence around them is short."""

import sys

import gamspy as gp

from minlplib.farm_layout.data_loader import Data, load

OPTIONS = gp.Options(relative_optimality_gap=1e-6)


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    fields = range(1, len(data.areas) + 1)

    # Sets
    i = gp.Set(m, "i", records=fields, description="fields")
    j = gp.Alias(m, "j", i)
    d = gp.Set(m, "d", records=["x", "y"], description="directions")

    # Parameters
    area = gp.Parameter(
        m,
        "area",
        domain=i,
        records=list(zip(fields, data.areas, strict=True)),
        description="of a field",
    )

    # Variables
    farm = gp.Variable(
        m, "farm", type="positive", domain=d, description="length of the farm"
    )
    start = gp.Variable(
        m, "start", type="positive", domain=[i, d], description="where a field starts"
    )
    side = gp.Variable(
        m, "side", type="positive", domain=[i, d], description="length of a field"
    )
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[i, j, d],
        description="1 if the first field ends before the second one starts",
    )
    farm.up[d] = data.most_side
    side.lo[i, d] = data.least_side
    side.up[i, d] = data.most_side

    # Equations
    inside = gp.Equation(m, "inside", domain=[i, d], description="fields are inside")
    inside[i, d] = start[i, d] + side[i, d] <= farm[d]
    field_area = gp.Equation(m, "field_area", domain=i, description="fields are large")
    field_area[i] = side[i, "x"] * side[i, "y"] >= area[i]
    farm_area = gp.Equation(m, "farm_area", description="the farm holds all fields")
    farm_area[...] = farm["x"] * farm["y"] >= gp.Sum(i, area[i])
    apart = gp.Equation(m, "apart", domain=[i, j, d], description="if one is before")
    apart[i, j, d].where[gp.Ord(i) != gp.Ord(j)] = start[i, d] + side[i, d] <= (
        start[j, d] + data.most_side * (1 - before[i, j, d])
    )
    no_overlap = gp.Equation(
        m, "no_overlap", domain=[i, j], description="one field is before the other"
    )
    no_overlap[i, j].where[gp.Ord(i) < gp.Ord(j)] = (
        gp.Sum(d, before[i, j, d] + before[j, i, d]) == 1
    )

    # Objective
    return gp.Model(
        m,
        "farm_layout",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=2 * gp.Sum(d, farm[d]),
    )


def main() -> None:
    model = build_model(load(*sys.argv[1:2]))
    model.solve(solver="CPLEX", options=OPTIONS)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Length of the fence: {model.objective_value:.4f}")
    m = model.container
    start, side = m["start"].toDict(), m["side"].toDict()
    for field in m["i"].toList():
        print(
            f"Field {field}: starts at ({start.get((field, 'x'), 0):.3f}, "
            f"{start.get((field, 'y'), 0):.3f}), "
            f"{side[field, 'x']:.3f} by {side[field, 'y']:.3f}"
        )


if __name__ == "__main__":
    main()
