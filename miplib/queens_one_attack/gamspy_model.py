"""Place the most queens so that each one attacks at most one other queen."""

import sys

import gamspy as gp


def build_model(size: int) -> gp.Model:
    m = gp.Container()

    # Sets
    r = gp.Set(m, "r", records=range(1, size + 1), description="rows")
    c = gp.Set(m, "c", records=range(1, size + 1), description="columns")
    k = gp.Set(
        m,
        "k",
        records=["none", "row", "column", "up", "down"],
        description="how a queen attacks another one",
    )
    d = gp.Set(
        m,
        "d",
        domain=k,
        records=["row", "column", "up", "down"],
        description="directions",
    )
    n = gp.Set(
        m, "n", records=range(1, 2 * size), description="number of a line on the board"
    )
    on = gp.Set(m, "on", domain=[r, c, k, n], description="the square is on this line")
    on[r, c, "row", n] = n.val == r.val
    on[r, c, "column", n] = n.val == c.val
    on[r, c, "up", n] = n.val == r.val + c.val - 1
    on[r, c, "down", n] = n.val == r.val - c.val + size

    # Variables
    queen = gp.Variable(
        m,
        "queen",
        type="binary",
        domain=[r, c, k],
        description="1 if a queen is here and attacks another one like this",
    )
    pair = gp.Variable(
        m,
        "pair",
        type="binary",
        domain=[k, n],
        description="1 if two queens on this line attack each other",
    )

    # Equations
    two = gp.Equation(m, "two", domain=[k, n], description="a pair has two queens")
    two[d[k], n] = gp.Sum(on[r, c, k, n], queen[r, c, k]) == 2 * pair[k, n]
    other = gp.Alias(m, "other", alias_with=k)
    one = gp.Equation(
        m, "one", domain=[k, n], description="a line has one pair or one other queen"
    )
    one[d[k], n] = (
        gp.Sum(
            gp.Domain(r, c, other).where[on[r, c, k, n] & ~other.sameAs(k)],
            queen[r, c, other],
        )
        + pair[k, n]
        <= 1
    )

    return gp.Model(
        m,
        "queens_one_attack",
        equations=[two, one],
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=gp.Sum([r, c, k], queen[r, c, k]),
    )


def solve(model: gp.Model) -> None:
    # The number of queens is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(absolute_optimality_gap=0.99, relative_optimality_gap=0)
    model.solve(solver="CPLEX", options=options)


def get_queens(model: gp.Model) -> list[tuple[int, int]]:
    """Return the row and column of each queen."""
    queen = model.container["queen"].toDict()
    return [(int(r), int(c)) for (r, c, _), value in queen.items() if value > 0.5]


def main(size: int) -> None:
    model = build_model(size)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(
        f"{model.objective_value:.0f} queens, "
        f"upper bound {model.objective_estimation:.2f}"
    )
    queens = get_queens(model)
    for row in range(1, size + 1):
        print("".join("*" if (row, c) in queens else "-" for c in range(1, size + 1)))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
