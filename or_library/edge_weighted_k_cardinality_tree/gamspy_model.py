"""Edge-weighted k-cardinality tree: find the lightest tree with k edges in a graph."""

import sys

import gamspy as gp

from or_library.edge_weighted_k_cardinality_tree.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    size = data.size

    # Sets
    i = gp.Set(m, "i", records=data.nodes, description="nodes")
    j = gp.Alias(m, "j", i)

    # The tree uses each edge in one of its two directions, away from the root.
    arc = gp.Set(
        m,
        "arc",
        domain=[i, j],
        records=data.edges[["start", "end"]],
        description="both directions of each edge",
    )
    arc[j, i].where[arc[i, j]] = True

    # Parameters
    weight = gp.Parameter(
        m,
        "weight",
        domain=[i, j],
        records=data.edges,
        description="weight of the edge between i and j",
    )
    weight[j, i].where[weight[i, j]] = weight[i, j]

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[i, j],
        description="1 if the tree goes from i to j",
    )
    root = gp.Variable(
        m, "root", type="binary", domain=i, description="1 if the tree starts at i"
    )
    inside = gp.Variable(
        m, "inside", type="binary", domain=i, description="1 if i is in the tree"
    )
    flow = gp.Variable(
        m, "flow", type="positive", domain=[i, j], description="flow from i to j"
    )

    # Equations
    one_root = gp.Equation(m, "one_root", description="the tree starts at one node")
    one_root[...] = gp.Sum(i, root[i]) == 1
    count_edges = gp.Equation(m, "count_edges", description="the tree has k edges")
    count_edges[...] = gp.Sum(arc[i, j], use[i, j]) == size
    enter = gp.Equation(
        m, "enter", domain=j, description="one edge leads to each node but the root"
    )
    enter[j] = gp.Sum(arc[i, j], use[i, j]) + root[j] == inside[j]
    # The root gets one unit of flow for each node in the tree, and each node keeps one.
    # So all nodes in the tree are connected to the root.
    keep_one = gp.Equation(
        m, "keep_one", domain=j, description="each node in the tree keeps one unit"
    )
    keep_one[j] = (
        gp.Sum(arc[i, j], flow[i, j]) + (size + 1) * root[j]
        == gp.Sum(arc[j, i], flow[j, i]) + inside[j]
    )
    limit_flow = gp.Equation(
        m, "limit_flow", domain=[i, j], description="flow only on edges of the tree"
    )
    limit_flow[arc[i, j]] = flow[i, j] <= size * use[i, j]
    # The model is complete without the next two, but they help the solver.
    one_direction = gp.Equation(
        m,
        "one_direction",
        domain=[i, j],
        description="an edge has one direction, and both of its ends are in the tree",
    )
    one_direction[arc[i, j]] = use[i, j] + use[j, i] <= inside[i]
    lowest_root = gp.Equation(
        m,
        "lowest_root",
        domain=i,
        description="the root is the node with the lowest number",
    )
    lowest_root[i] = gp.Sum(j.where[j.val > i.val], root[j]) <= 1 - inside[i]

    return gp.Model(
        m,
        "k_tree",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(arc[i, j], weight[i, j] * use[i, j]),
    )


def get_edges(model: gp.Model) -> list[tuple[int, int]]:
    """Return the edges of the tree, each in the direction away from the root."""
    used = model.container["use"].toDict()
    return [(int(i), int(j)) for (i, j), value in used.items() if value > 0.5]


def main(name: str = "example-6") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total weight {model.objective_value:.0f}")
    print("Edges:", ", ".join(f"{i}-{j}" for i, j in get_edges(model)))


if __name__ == "__main__":
    main(*sys.argv[1:])
