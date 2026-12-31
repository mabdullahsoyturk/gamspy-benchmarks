"""Graph coloring: color nodes with few colors, so that neighbors differ."""

import sys

import gamspy as gp

from or_library.graph_coloring.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.nodes, description="nodes")
    s = gp.Set(m, "s", records=data.groups, description="groups of nodes without edges")
    contains = gp.Set(
        m,
        "contains",
        domain=[i, s],
        records=data.members,
        description="node i is in group s",
    )

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=s,
        description="1 if group s gets a color of its own",
    )

    # Equations
    color_node = gp.Equation(
        m, "color_node", domain=i, description="each node is in a group with a color"
    )
    color_node[i] = gp.Sum(contains[i, s], use[s]) >= 1

    # Objective
    colors = gp.Sum(s, use[s])

    return gp.Model(
        m,
        "graph_coloring",
        equations=[color_node],
        problem="MIP",
        sense="min",
        objective=colors,
    )


def get_coloring(model: gp.Model, data: Data) -> dict[int, int]:
    """Return the color of each node. Colors are numbered from 1."""
    use = model.container["use"].records
    members = data.members.groupby("group")["node"]
    coloring: dict[int, int] = {}
    for color, group in enumerate(use.loc[use["level"] > 0.5, "s"].astype(int), 1):
        for node in members.get_group(group):
            # A node in several groups can have the color of any of them.
            coloring.setdefault(node, color)
    return coloring


def main(name: str = "gcol3") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: {model.objective_value:.0f} colors")
    coloring = get_coloring(model, data)
    for color in sorted(set(coloring.values())):
        print(f"Color {color}:", *sorted(n for n, c in coloring.items() if c == color))


if __name__ == "__main__":
    main(*sys.argv[1:])
