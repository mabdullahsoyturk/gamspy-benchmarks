"""Find the pathwidth of a graph with an order of its vertices."""

import sys

import gamspy as gp

from miplib.pathwidth.data_loader import Edges, load


def build_model(edges: Edges) -> gp.Model:
    m = gp.Container()
    vertices = sorted({vertex for edge in edges for vertex in edge})

    # Sets
    i = gp.Set(m, "i", records=vertices, description="vertices")
    j = gp.Alias(m, "j", alias_with=i)
    # After the last step, all vertices are in, and nothing is open.
    t = gp.Set(m, "t", records=range(1, len(vertices)), description="steps")
    neighbor = gp.Set(
        m,
        "neighbor",
        domain=[i, j],
        records=[*edges, *((two, one) for one, two in edges)],
        description="vertices with an edge",
    )

    # Variables
    inside = gp.Variable(
        m,
        "inside",
        type="binary",
        domain=[i, t],
        description="1 if the vertex is one of the first t",
    )
    is_open = gp.Variable(
        m,
        "is_open",
        type="binary",
        domain=[i, t],
        description="1 if it is one of the first t and has a neighbor that isn't",
    )
    width = gp.Variable(m, "width", type="positive", description="most open vertices")

    # Equations
    count = gp.Equation(m, "count", domain=t, description="each step adds one vertex")
    count[t] = gp.Sum(i, inside[i, t]) == t.val
    stay = gp.Equation(m, "stay", domain=[i, t], description="no vertex goes out again")
    stay[i, t].where[t.val > 1] = inside[i, t] >= inside[i, t.lag(1)]
    meaning = gp.Equation(
        m, "meaning", domain=[i, j, t], description="meaning of an open vertex"
    )
    meaning[neighbor[i, j], t] = is_open[i, t] >= inside[i, t] - inside[j, t]
    most = gp.Equation(m, "most", domain=t, description="number of open vertices")
    most[t] = gp.Sum(i, is_open[i, t]) <= width

    return gp.Model(
        m,
        "pathwidth",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=1 * width,
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The width is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_order(model: gp.Model) -> list[int]:
    """Return the vertices in their order."""
    inside = model.container["inside"].toDense().round().sum(axis=1)
    vertices = model.container["i"].toList()
    steps = dict(zip(vertices, inside, strict=True))
    return sorted(map(int, vertices), key=lambda vertex: -steps[str(vertex)])


def main(name: str = "myciel3") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")
    print(f"Width: {model.objective_value:.0f}")
    print("Order:", ", ".join(map(str, get_order(model))))


if __name__ == "__main__":
    main(*sys.argv[1:])
