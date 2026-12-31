"""Steiner problem in graphs: connect some nodes of a graph at the lowest cost."""

import sys

import gamspy as gp
import pandas as pd

from or_library.steiner_problem_in_graphs.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    # The network can use each edge in one of two directions.
    turned = data.edges.rename(columns={"start": "end", "end": "start"})
    arcs = pd.concat([data.edges, turned])[["start", "end", "cost"]]
    first, *others = data.terminals

    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=range(1, data.nodes + 1), description="nodes")
    j = gp.Alias(m, "j", i)
    arc = gp.Set(
        m,
        "arc",
        domain=[i, j],
        records=arcs[["start", "end"]],
        description="edges from i to j, in both directions",
    )
    k = gp.Set(
        m,
        "k",
        domain=i,
        records=others,
        description="nodes to connect, but not the first one",
    )

    # Parameters
    cost = gp.Parameter(
        m,
        "cost",
        domain=[i, j],
        records=arcs,
        description="cost of the edge from i to j",
    )
    balance = gp.Parameter(
        m,
        "balance",
        domain=[k, i],
        records=[(end, first, 1) for end in others]
        + [(end, end, -1) for end in others],
        description="1 at the start of the way to k, -1 at its end, 0 between",
    )

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[i, j],
        description="1 if the network has the edge from i to j",
    )
    way = gp.Variable(
        m,
        "way",
        type="positive",
        domain=[k, i, j],
        description="1 if the way from the first node to k goes from i to j",
    )

    # Equations
    follow_way = gp.Equation(
        m,
        "follow_way",
        domain=[k, i],
        description="the way leads from the first node to k",
    )
    follow_way[k, i] = (
        gp.Sum(arc[i, j], way[k, i, j]) - gp.Sum(arc[j, i], way[k, j, i])
        == balance[k, i]
    )
    use_edge = gp.Equation(
        m,
        "use_edge",
        domain=[k, i, j],
        description="ways only use edges of the network",
    )
    use_edge[k, arc[i, j]] = way[k, i, j] <= use[i, j]

    return gp.Model(
        m,
        "steiner_network",
        equations=[follow_way, use_edge],
        problem="MIP",
        sense="min",
        objective=gp.Sum(arc[i, j], cost[i, j] * use[i, j]),
    )


def get_edges(model: gp.Model) -> list[tuple[int, int]]:
    """Return the used edges. Each leads away from the first node to connect."""
    used = model.container["use"].toDict()
    return [(int(i), int(j)) for (i, j), value in used.items() if value > 0.5]


def main(name: str = "steinb1") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:.0f}")
    print("Edges:", ", ".join(f"{i}-{j}" for i, j in get_edges(model)))


if __name__ == "__main__":
    main(*sys.argv[1:])
