"""Graph partitioning: split the nodes so that the weight inside the parts is low."""

import sys

import gamspy as gp

from minlplib.graph_partitioning.data_loader import Data, load

# All weights are whole numbers, so a gap below 1 is enough.
OPTIONS = gp.Options(relative_optimality_gap=0, absolute_optimality_gap=0.99)


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    edges = data.edges
    nodes = sorted(set(edges["first"]) | set(edges["second"]))

    # Sets
    i = gp.Set(m, "i", records=nodes, description="nodes")
    j = gp.Alias(m, "j", i)
    p = gp.Set(
        m,
        "p",
        records=[f"part-{number}" for number in range(1, data.parts + 1)],
        description="parts",
    )
    edge = gp.Set(
        m, "edge", domain=[i, j], records=edges[["first", "second"]], description="edge"
    )

    # Parameters
    weight = gp.Parameter(
        m, "weight", domain=[i, j], records=edges, description="of an edge"
    )

    # Variables
    chosen = gp.Variable(
        m,
        "chosen",
        type="binary",
        domain=[i, p],
        description="1 if the node is in the part",
    )
    inside = gp.Variable(
        m,
        "inside",
        type="positive",
        domain=[i, j],
        description="1 if both ends of the edge are in the same part",
    )
    # The parts are the same, so the first node can go into the first one.
    chosen.fx[i, p].where[(gp.Ord(i) == 1) & (gp.Ord(p) == 1)] = 1

    # Equations
    one_part = gp.Equation(m, "one_part", domain=i, description="each node is in one")
    one_part[i] = gp.Sum(p, chosen[i, p]) == 1
    same = gp.Equation(m, "same", domain=[i, j, p], description="both are in the part")
    same[edge[i, j], p] = inside[i, j] >= chosen[i, p] + chosen[j, p] - 1
    only_first = gp.Equation(m, "only_first", domain=[i, j, p], description="only one")
    only_first[edge[i, j], p] = inside[i, j] <= 1 - chosen[i, p] + chosen[j, p]
    only_second = gp.Equation(
        m, "only_second", domain=[i, j, p], description="only one"
    )
    only_second[edge[i, j], p] = inside[i, j] <= 1 + chosen[i, p] - chosen[j, p]

    # Objective
    return gp.Model(
        m,
        "graph_partitioning",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(edge[i, j], weight[i, j] * inside[i, j]),
    )


def main() -> None:
    model = build_model(load(*sys.argv[1:2], *map(int, sys.argv[2:3])))
    model.solve(options=OPTIONS)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Weight inside the parts: {round(model.objective_value):,}")
    parts: dict[str, list[str]] = {}
    for (node, part), value in model.container["chosen"].toDict().items():
        if value > 0.5:
            parts.setdefault(part, []).append(node)
    for part in sorted(parts):
        print(f"{part}: {' '.join(parts[part])}")


if __name__ == "__main__":
    main()
