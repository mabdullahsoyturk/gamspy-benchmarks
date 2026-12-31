"""Cut a square into the fewest smaller squares with integer sides."""

import sys

import gamspy as gp


def build_model(size: int) -> gp.Model:
    m = gp.Container()

    # Sets
    cells = range(1, size + 1)
    r = gp.Set(m, "r", records=cells, description="rows")
    c = gp.Set(m, "c", records=cells, description="columns")
    row = gp.Alias(m, "row", alias_with=r)
    column = gp.Alias(m, "column", alias_with=c)
    s = gp.Set(m, "s", records=range(1, size), description="sides of a small square")
    fits = gp.Set(
        m,
        "fits",
        domain=[s, r, c],
        description="a square with this side and this first cell is in the large one",
    )
    fits[s, r, c] = (r.val + s.val - 1 <= size) & (c.val + s.val - 1 <= size)

    # Variables
    cut = gp.Variable(
        m,
        "cut",
        type="binary",
        domain=[s, r, c],
        description="1 if there is a square with this side and this first cell",
    )

    # Equations
    cover = gp.Equation(
        m, "cover", domain=[row, column], description="a cell is in one small square"
    )
    cover[row, column] = (
        gp.Sum(
            fits[s, r, c].where[
                (r.val <= row.val)
                & (row.val < r.val + s.val)
                & (c.val <= column.val)
                & (column.val < c.val + s.val)
            ],
            cut[s, r, c],
        )
        == 1
    )

    return gp.Model(
        m,
        "squaring_the_square",
        equations=[cover],
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(fits[s, r, c], cut[s, r, c]),
    )


def solve(model: gp.Model) -> None:
    # The number of squares is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(absolute_optimality_gap=0.99, relative_optimality_gap=0)
    model.solve(solver="CPLEX", options=options)


def get_squares(model: gp.Model) -> list[tuple[int, int, int]]:
    """Return the side, first row and first column of each small square."""
    cut = model.container["cut"].toDict()
    return [tuple(map(int, key)) for key, value in cut.items() if value > 0.5]


def main(size: int) -> None:
    model = build_model(size)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(
        f"{model.objective_value:.0f} squares, "
        f"lower bound {model.objective_estimation:.2f}"
    )
    letters = [["" for _ in range(size)] for _ in range(size)]
    for number, (side, row, column) in enumerate(get_squares(model)):
        for down in range(side):
            for right in range(side):
                letters[row + down - 1][column + right - 1] = chr(ord("A") + number)
    for line in letters:
        print(" ".join(line))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 13)
