"""Connect equal numbers on a grid by paths that don't touch each other."""

import sys

import gamspy as gp

from miplib.numberlink.data_loader import Cell, Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    x = gp.Set(m, "x", records=range(1, data.columns + 1), description="columns")
    y = gp.Set(m, "y", records=range(1, data.rows + 1), description="rows")
    k = gp.Set(
        m,
        "k",
        records=[f"k{number}" for number in range(1, len(data.pairs) + 1)],
        description="numbers",
    )
    end = gp.Set(
        m,
        "end",
        domain=[k, x, y],
        records=[
            (f"k{number}", *cell)
            for number, pair in enumerate(data.pairs, start=1)
            for cell in pair
        ],
        description="cells with this number",
    )

    # Variables
    use = gp.Variable(
        m,
        "use",
        type="binary",
        domain=[k, x, y],
        description="1 if the path of the number uses the cell",
    )
    right = gp.Variable(
        m,
        "right",
        type="binary",
        domain=[k, x, y],
        description="1 if the path connects this cell and the next one to the right",
    )
    down = gp.Variable(
        m,
        "down",
        type="binary",
        domain=[k, x, y],
        description="1 if the path connects this cell and the one below",
    )
    right.fx[k, x, y].where[gp.Ord(x) == gp.Card(x)] = 0
    down.fx[k, x, y].where[gp.Ord(y) == gp.Card(y)] = 0
    use.fx[end[k, x, y]] = 1

    # Equations
    once = gp.Equation(m, "once", domain=[x, y], description="one path for a cell")
    once[x, y] = gp.Sum(k, use[k, x, y]) <= 1
    sides = gp.Equation(
        m,
        "sides",
        domain=[k, x, y],
        description="a path enters and leaves a cell, but has one side at its ends",
    )
    sides[k, x, y] = (
        right[k, x, y] + right[k, x.lag(1), y] + down[k, x, y] + down[k, x, y.lag(1)]
        == 2 * use[k, x, y] - gp.Number(1).where[end[k, x, y]]
    )

    # In a shortest path, two neighbors are always next to each other in the path.
    # Otherwise, there is a shortcut.
    straight = gp.Equation(
        m, "straight", domain=[k, x, y], description="no shortcut to the right"
    )
    straight[k, x, y].where[gp.Ord(x) < gp.Card(x)] = (
        right[k, x, y] >= use[k, x, y] + use[k, x.lead(1), y] - 1
    )
    straight_down = gp.Equation(
        m, "straight_down", domain=[k, x, y], description="no shortcut down"
    )
    straight_down[k, x, y].where[gp.Ord(y) < gp.Card(y)] = (
        down[k, x, y] >= use[k, x, y] + use[k, x, y.lead(1)] - 1
    )
    # These follow from "sides" for whole numbers, but they help the solver.
    from_left = gp.Equation(
        m, "from_left", domain=[k, x, y], description="a path uses its cells"
    )
    from_left[k, x, y] = right[k, x, y] <= use[k, x, y]
    to_right = gp.Equation(
        m, "to_right", domain=[k, x, y], description="a path uses its cells"
    )
    to_right[k, x, y].where[gp.Ord(x) > 1] = right[k, x.lag(1), y] <= use[k, x, y]
    from_top = gp.Equation(
        m, "from_top", domain=[k, x, y], description="a path uses its cells"
    )
    from_top[k, x, y] = down[k, x, y] <= use[k, x, y]
    to_bottom = gp.Equation(
        m, "to_bottom", domain=[k, x, y], description="a path uses its cells"
    )
    to_bottom[k, x, y].where[gp.Ord(y) > 1] = down[k, x, y.lag(1)] <= use[k, x, y]

    return gp.Model(
        m,
        "numberlink",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        # Without this, there could be extra circles.
        objective=gp.Sum([k, x, y], right[k, x, y] + down[k, x, y]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The length is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_cells(model: gp.Model) -> dict[Cell, int]:
    """Return the number of each cell that a path uses."""
    return {
        (int(x), int(y)): int(k[1:])
        for (k, x, y), value in model.container["use"].toDict().items()
        if value > 0.5
    }


def main(name: str = "small") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Total length: {model.objective_value:.0f}")
    cells = get_cells(model)
    for y in range(1, data.rows + 1):
        row = [str(cells.get((x, y), ".")) for x in range(1, data.columns + 1)]
        print(" ".join(f"{cell:>2}" for cell in row))


if __name__ == "__main__":
    main(*sys.argv[1:])
