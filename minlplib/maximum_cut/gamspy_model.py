"""Maximum cut: split the nodes of a graph in two so that the cut is heavy."""

import sys

import gamspy as gp

from minlplib.maximum_cut.data_loader import Data, load

# All weights are whole numbers, so a gap below 1 is enough.
OPTIONS = gp.Options(relative_optimality_gap=0, absolute_optimality_gap=0.99)


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    edges = data.edges
    ends = edges.reset_index(names="edge")
    nodes = sorted(set(edges["first"]) | set(edges["second"]))
    names = sorted({square for square, _ in data.squares})

    # Sets
    i = gp.Set(m, "i", records=nodes, description="nodes")
    e = gp.Set(m, "e", records=edges.index, description="edges")
    s = gp.Set(m, "s", records=names, description="cycles of four edges")
    first = gp.Set(m, "first", domain=[e, i], records=ends[["edge", "first"]])
    second = gp.Set(m, "second", domain=[e, i], records=ends[["edge", "second"]])
    in_square = gp.Set(m, "in_square", domain=[s, e], records=data.squares)

    # Parameters
    weight = gp.Parameter(
        m, "weight", domain=e, records=edges["weight"], description="of an edge"
    )

    # Variables
    part = gp.Variable(
        m, "part", type="binary", domain=i, description="1 for the second part"
    )
    cut = gp.Variable(
        m,
        "cut",
        type="positive",
        domain=e,
        description="1 if the ends of the edge are in different parts",
    )
    cut.up[e] = 1
    # Swapping the parts doesn't change the cut.
    part.fx[i].where[gp.Ord(i) == 1] = 0

    # Equations
    one, other = gp.Sum(first[e, i], part[i]), gp.Sum(second[e, i], part[i])
    both_first = gp.Equation(m, "both_first", domain=e, description="not cut")
    both_first[e] = cut[e] <= one + other
    both_second = gp.Equation(m, "both_second", domain=e, description="not cut")
    both_second[e] = cut[e] <= 2 - one - other
    first_cut = gp.Equation(m, "first_cut", domain=e, description="cut")
    first_cut[e] = cut[e] >= one - other
    second_cut = gp.Equation(m, "second_cut", domain=e, description="cut")
    second_cut[e] = cut[e] >= other - one
    # On the way around a cycle, the part changes an even number of times. These
    # constraints aren't necessary, but they make the model much stronger.
    f = gp.Alias(m, "f", e)
    whole = gp.Sum(in_square[s, f], cut[f])
    not_one = gp.Equation(m, "not_one", domain=[s, e], description="not only this one")
    not_one[s, e].where[in_square[s, e]] = cut[e] <= whole - cut[e]
    not_three = gp.Equation(
        m, "not_three", domain=[s, e], description="not all except for this one"
    )
    not_three[s, e].where[in_square[s, e]] = whole - cut[e] <= 2 + cut[e]

    # Objective
    return gp.Model(
        m,
        "maximum_cut",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=gp.Sum(e, weight[e] * cut[e]),
    )


def main() -> None:
    model = build_model(load(*sys.argv[1:2]))
    model.solve(options=OPTIONS)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Weight of the cut: {round(model.objective_value):,}")
    part = model.container["part"].toDict()
    second = [node for node, value in part.items() if value > 0.5]
    print(f"Second part ({len(second)} of {len(part)} nodes): {' '.join(second)}")


if __name__ == "__main__":
    main()
