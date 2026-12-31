"""Pack cubes with the sides 1 to n into a box with the smallest sum of sides."""

import sys

import gamspy as gp


def build_model(largest: int) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(
        m, "i", records=range(1, largest + 1), description="cubes, named by their side"
    )
    j = gp.Alias(m, "j", alias_with=i)
    d = gp.Set(m, "d", records=["length", "width", "height"], description="directions")

    # Variables
    start = gp.Variable(
        m,
        "start",
        type="positive",
        domain=[i, d],
        description="where a cube starts in the box",
    )
    box = gp.Variable(m, "box", type="positive", domain=d, description="sides")
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[i, j, d],
        description="1 if cube i ends before cube j starts",
    )
    # All cubes in one line need this side.
    longest = sum(range(1, largest + 1))
    box.up[d] = longest

    # Equations
    inside = gp.Equation(m, "inside", domain=[i, d], description="cube is in the box")
    inside[i, d] = start[i, d] + i.val <= box[d]
    order = gp.Equation(m, "order", domain=[i, j, d], description="meaning of before")
    order[i, j, d].where[i.val != j.val] = start[i, d] + i.val <= start[
        j, d
    ] + longest * (1 - before[i, j, d])
    apart = gp.Equation(m, "apart", domain=[i, j], description="cubes don't overlap")
    apart[i, j].where[i.val < j.val] = gp.Sum(d, before[i, j, d] + before[j, i, d]) >= 1
    turn = gp.Equation(
        m, "turn", domain=d, description="turn the box so that its sides are sorted"
    )
    turn[d].where[gp.Ord(d) > 1] = box[d] <= box[d.lag(1)]

    return gp.Model(
        m,
        "cubes_in_smallest_box",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(d, box[d]),
    )


def solve(model: gp.Model) -> None:
    # The best sum of sides is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(absolute_optimality_gap=0.99, relative_optimality_gap=0)
    model.solve(solver="CPLEX", options=options)


def main(largest: int) -> None:
    model = build_model(largest)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    m = model.container
    print(f"Sum of sides: {model.objective_value:.0f}")
    print("Box:", " x ".join(f"{side:.0f}" for side in m["box"].toDense()))
    for cube, place in zip(m["i"].toList(), m["start"].toDense(), strict=True):
        print(f"Cube {cube} starts at", ", ".join(f"{value:.0f}" for value in place))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
