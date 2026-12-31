"""Single-row facility layout: order departments on a line to keep distances short."""

import sys

import gamspy as gp

from minlplib.single_row_layout.data_loader import Data, load

# The barrier method (4) is much faster here than the simplex method.
OPTIONS = {
    "solver": "CPLEX",
    "solver_options": {"startalg": 4},
    "options": gp.Options(relative_optimality_gap=0),
}


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.lengths.index, description="departments")
    j, k, d = (gp.Alias(m, name, i) for name in "jkd")

    # Parameters
    length = gp.Parameter(
        m, "length", domain=i, records=data.lengths, description="of a department"
    )
    weight = gp.Parameter(
        m,
        "weight",
        domain=[i, j],
        records=data.weights,
        description="cost for a distance of 1 between two departments",
    )

    # Variables
    between = gp.Variable(
        m,
        "between",
        type="binary",
        domain=[i, j, d],
        description="1 if the last department is between the other two",
    )

    # Equations
    triple = (gp.Ord(i) < gp.Ord(j)) & (gp.Ord(j) < gp.Ord(k))
    one_between = gp.Equation(
        m,
        "one_between",
        domain=[i, j, k],
        description="one of three departments is between the others",
    )
    one_between[i, j, k].where[triple] = (
        between[i, j, k] + between[i, k, j] + between[j, k, i] == 1
    )
    # Each department has a left and a right side. It is between two others if they are
    # on different sides, so this holds for none or two of the pairs of three others.
    others = triple & (gp.Ord(d) != gp.Ord(i))
    others = others & (gp.Ord(d) != gp.Ord(j)) & (gp.Ord(d) != gp.Ord(k))
    ij, ik, jk = between[i, j, d], between[i, k, d], between[j, k, d]
    not_only_ij = gp.Equation(m, "not_only_ij", domain=[i, j, k, d])
    not_only_ij[i, j, k, d].where[others] = ij <= ik + jk
    not_only_ik = gp.Equation(m, "not_only_ik", domain=[i, j, k, d])
    not_only_ik[i, j, k, d].where[others] = ik <= ij + jk
    not_only_jk = gp.Equation(m, "not_only_jk", domain=[i, j, k, d])
    not_only_jk[i, j, k, d].where[others] = jk <= ij + ik
    not_all = gp.Equation(m, "not_all", domain=[i, j, k, d])
    not_all[i, j, k, d].where[others] = ij + ik + jk <= 2

    # Objective
    half_lengths = gp.Sum([i, j], weight[i, j] * (length[i] + length[j]) / 2)
    pair = (gp.Ord(i) < gp.Ord(j)) & (gp.Ord(d) != gp.Ord(i)) & (gp.Ord(d) != gp.Ord(j))
    return gp.Model(
        m,
        "single_row_layout",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=half_lengths
        + gp.Sum(
            gp.Domain(i, j, d).where[pair], weight[i, j] * length[d] * between[i, j, d]
        ),
    )


def find_order(model: gp.Model) -> list[int]:
    """Return the departments from one end of the line to the other."""
    inside: dict[tuple[int, int], int] = {}
    for (i, j, _), value in model.container["between"].toDict().items():
        inside[int(i), int(j)] = inside.get((int(i), int(j)), 0) + round(value)
    # The departments at the ends have all others between them.
    start = max(inside, key=inside.__getitem__)[0]
    count = {
        pair[0] if pair[1] == start else pair[1]: number
        for pair, number in inside.items()
        if start in pair
    }
    return [start, *sorted(count, key=count.__getitem__)]


def main() -> None:
    model = build_model(load(*sys.argv[1:2]))
    model.solve(**OPTIONS)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:,.1f}")
    print("Order:", " ".join(map(str, find_order(model))))


if __name__ == "__main__":
    main()
