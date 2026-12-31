"""Bipartite crossing minimization: order the nodes so that the fewest edges cross."""

import sys

import gamspy as gp

from minlplib.crossing_minimization.data_loader import Data, load

OPTIONS = gp.Options(relative_optimality_gap=0, absolute_optimality_gap=0.99)


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    n = gp.Set(m, "n", records=range(1, data.nodes + 1), description="nodes of a layer")
    i, j, k = (gp.Alias(m, name, n) for name in "ijk")
    layer = gp.Set(m, "layer", records=["top", "bottom"], description="layers")
    edge = gp.Set(
        m,
        "edge",
        domain=[n, n],
        records=data.edges,
        description="node in the top layer and node in the bottom layer",
    )

    # Variables
    before = gp.Variable(
        m,
        "before",
        type="binary",
        domain=[layer, n, n],
        description="1 if the first node is to the left of the second one",
    )

    # Equations
    one_order = gp.Equation(
        m, "one_order", domain=[layer, i, j], description="one of them is on the left"
    )
    one_order[layer, i, j].where[gp.Ord(i) < gp.Ord(j)] = (
        before[layer, i, j] + before[layer, j, i] == 1
    )
    no_cycle = gp.Equation(
        m,
        "no_cycle",
        domain=[layer, i, j, k],
        description="three nodes can't all be to the left of the next one",
    )
    first = (gp.Ord(i) < gp.Ord(j)) & (gp.Ord(i) < gp.Ord(k)) & (gp.Ord(j) != gp.Ord(k))
    no_cycle[layer, i, j, k].where[first] = (
        before[layer, i, j] + before[layer, j, k] + before[layer, k, i] <= 2
    )

    # Objective
    p, q = gp.Alias(m, "p", n), gp.Alias(m, "q", n)
    different = (gp.Ord(i) != gp.Ord(j)) & (gp.Ord(p) != gp.Ord(q))
    return gp.Model(
        m,
        "crossing_minimization",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(
            gp.Domain(i, p, j, q).where[edge[i, p] & edge[j, q] & different],
            before["top", i, j] * before["bottom", q, p],
        ),
    )


def list_orders(model: gp.Model) -> dict[str, list[int]]:
    """Return the nodes of each layer from left to right."""
    nodes = [int(node) for node in model.container["n"].toList()]
    after = {layer: dict.fromkeys(nodes, 0.0) for layer in ("top", "bottom")}
    for (layer, node, _), value in model.container["before"].toDict().items():
        after[layer][int(node)] += value
    return {
        layer: sorted(count, key=count.__getitem__, reverse=True)
        for layer, count in after.items()
    }


def main() -> None:
    model = build_model(load(*sys.argv[1:2]))
    model.solve(solver="CPLEX", options=OPTIONS)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Crossings: {round(model.objective_value)}")
    for layer, order in list_orders(model).items():
        print(f"Order of the {layer} layer: {' '.join(map(str, order))}")


if __name__ == "__main__":
    main()
