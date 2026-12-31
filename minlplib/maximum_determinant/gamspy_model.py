"""Maximum determinant: choose the entries 0 and 1 of a matrix."""

import sys
from itertools import combinations

import gamspy as gp

from minlplib.maximum_determinant.data_loader import Data, load

# The determinant is a whole number, so a gap below 1 is enough.
OPTIONS = gp.Options(relative_optimality_gap=0, absolute_optimality_gap=0.99)


def find_limit(size: int) -> int:
    """Return Hadamard's upper bound on the determinant of a matrix of this size."""
    # The square of the bound is a fraction of whole numbers, so there is no rounding.
    size_1 = size + 1
    limit = 0
    while (limit + 1) ** 2 * 4**size <= size_1**size_1:
        limit += 1
    return limit


def name_columns(columns: tuple[int, ...]) -> str:
    """Return a label that no row or column has, so that the order stays as it is."""
    return f"{{{' '.join(map(str, columns))}}}"


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    numbers = range(1, data.size + 1)
    subsets = [c for size in (0, *numbers) for c in combinations(numbers, size)]

    # Sets
    i = gp.Set(m, "i", records=numbers, description="rows")
    j = gp.Set(m, "j", records=numbers, description="columns")
    c = gp.Set(
        m, "c", records=map(name_columns, subsets), description="groups of columns"
    )
    b = gp.Alias(m, "b", c)

    # Parameters
    sign = gp.Parameter(
        m,
        "sign",
        domain=[i, c, b, j],
        records=[
            (
                len(columns),
                name_columns(columns),
                name_columns(columns[:place] + columns[place + 1 :]),
                column,
                (-1) ** (len(columns) + place + 1),
            )
            for columns in subsets
            for place, column in enumerate(columns)
        ],
        description="of a product, if the second group is the first without column j",
    )
    limit = gp.Parameter(
        m,
        "limit",
        domain=c,
        records=[(name_columns(s), find_limit(len(s))) for s in subsets],
        description="upper bound on the determinant",
    )

    # Variables
    entry = gp.Variable(
        m, "entry", type="binary", domain=[i, j], description="of the matrix"
    )
    minor = gp.Variable(
        m,
        "minor",
        domain=c,
        description="determinant of these columns and as many of the first rows",
    )
    product = gp.Variable(
        m, "product", domain=[i, c, b, j], description="of an entry and a minor"
    )
    minor.lo[c] = -limit[c]
    minor.up[c] = limit[c]
    minor.fx["{}"] = 1

    # Equations
    used = sign[i, c, b, j] != 0
    if_0_up = gp.Equation(m, "if_0_up", domain=[i, c, b, j])
    if_0_up[i, c, b, j].where[used] = product[i, c, b, j] <= limit[b] * entry[i, j]
    if_0_down = gp.Equation(m, "if_0_down", domain=[i, c, b, j])
    if_0_down[i, c, b, j].where[used] = product[i, c, b, j] >= -limit[b] * entry[i, j]
    if_1_up = gp.Equation(m, "if_1_up", domain=[i, c, b, j])
    if_1_up[i, c, b, j].where[used] = product[i, c, b, j] <= minor[b] + limit[b] * (
        1 - entry[i, j]
    )
    if_1_down = gp.Equation(m, "if_1_down", domain=[i, c, b, j])
    if_1_down[i, c, b, j].where[used] = product[i, c, b, j] >= minor[b] - limit[b] * (
        1 - entry[i, j]
    )
    expand = gp.Equation(
        m, "expand", domain=c, description="along the last row of the minor"
    )
    expand[c].where[gp.Ord(c) > 1] = minor[c] == gp.Sum(
        gp.Domain(i, b, j).where[used], sign[i, c, b, j] * product[i, c, b, j]
    )

    # Objective
    return gp.Model(
        m,
        "maximum_determinant",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=gp.Sum(c.where[c.last], minor[c]),
    )


def main() -> None:
    model = build_model(load(int(sys.argv[1])) if len(sys.argv) > 1 else load())
    model.solve(options=OPTIONS)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Determinant: {round(model.objective_value)}")
    rows: dict[str, list[str]] = {}
    for (row, _), value in model.container["entry"].toDict().items():
        rows.setdefault(row, []).append(str(round(value)))
    for row in rows.values():
        print(" ".join(row))


if __name__ == "__main__":
    main()
