"""Find the shortest program that computes a linear function."""

import sys
from itertools import count

import gamspy as gp

from miplib.linear_to_program.data_loader import load


def build_model(coefficients: list[int], lines: int) -> gp.Model:
    m = gp.Container()
    inputs = [f"p{number}" for number in range(1, len(coefficients) + 1)]
    names = [f"x{number}" for number in range(1, lines + 1)]

    # Sets
    v = gp.Set(m, "v", records=inputs + names, description="values: inputs and lines")
    u = gp.Alias(m, "u", alias_with=v)
    p = gp.Set(m, "p", domain=v, records=inputs, description="inputs")
    r = gp.Set(m, "r", domain=v, records=names, description="lines of the program")
    q = gp.Alias(m, "q", alias_with=r)
    s = gp.Set(m, "s", records=["one", "two"], description="operands of a line")
    earlier = gp.Set(
        m, "earlier", domain=[u, v], description="value u comes before value v"
    )
    earlier[u, v] = gp.Ord(u) < gp.Ord(v)

    # Parameters
    target = gp.Parameter(
        m,
        "target",
        domain=p,
        records=list(zip(inputs, coefficients, strict=True)),
        description="coefficients of the function",
    )
    largest = gp.Parameter(
        m, "largest", domain=v, description="largest possible coefficient of a value"
    )
    # A line can at most double the largest coefficient.
    largest[p] = 1
    largest[r] = gp.math.power(2, gp.Ord(r))

    # Variables
    take = gp.Variable(
        m,
        "take",
        type="binary",
        domain=[r, s, u],
        description="1 if value u is this operand of the line",
    )
    minus = gp.Variable(
        m,
        "minus",
        type="binary",
        domain=r,
        description="1 if the line changes a sign, 0 if it adds two values",
    )
    value = gp.Variable(
        m, "value", domain=[v, p], description="coefficient of the input in a value"
    )
    operand = gp.Variable(
        m,
        "operand",
        domain=[r, s, p],
        description="coefficient of the input in an operand",
    )
    value.lo[r, p] = -largest[r]
    value.up[r, p] = largest[r]
    value.fx[u, p].where[p[u]] = gp.Number(1).where[gp.math.same_as(u, p)]
    value.fx[names[-1], p] = target[p]
    # Without a second operand, this one is free, so that the sum below still holds.
    operand.lo[r, s, p] = -largest[r]
    operand.up[r, s, p] = largest[r]

    # Equations
    first = gp.Equation(m, "first", domain=r, description="each line has an operand")
    first[r] = gp.Sum(earlier[u, r], take[r, "one", u]) == 1
    second = gp.Equation(m, "second", domain=r, description="a sum has two operands")
    second[r] = gp.Sum(earlier[u, r], take[r, "two", u]) == 1 - minus[r]
    big = largest[r] + largest[u]
    least = gp.Equation(m, "least", domain=[r, s, u, p], description="taken value")
    least[r, s, u, p].where[earlier[u, r]] = operand[r, s, p] >= value[u, p] - big * (
        1 - take[r, s, u]
    )
    most = gp.Equation(m, "most", domain=[r, s, u, p], description="taken value")
    most[r, s, u, p].where[earlier[u, r]] = operand[r, s, p] <= value[u, p] + big * (
        1 - take[r, s, u]
    )
    add = gp.Equation(m, "add", domain=[r, p], description="sum of the operands")
    add[r, p] = value[r, p] == gp.Sum(s, operand[r, s, p])
    turn_least = gp.Equation(m, "turn_least", domain=[r, p], description="other sign")
    turn_least[r, p] = value[r, p] >= -operand[r, "one", p] - 2 * largest[r] * (
        1 - minus[r]
    )
    turn_most = gp.Equation(m, "turn_most", domain=[r, p], description="other sign")
    turn_most[r, p] = value[r, p] <= -operand[r, "one", p] + 2 * largest[r] * (
        1 - minus[r]
    )
    used = gp.Equation(m, "used", domain=r, description="a later line uses the line")
    used[r].where[gp.Ord(r) < lines] = (
        gp.Sum(gp.Domain(q, s).where[earlier[r, q]], take[q, s, r]) >= 1
    )
    sort = gp.Equation(
        m, "sort", domain=r, description="the first operand is the later one"
    )
    sort[r] = gp.Sum(earlier[u, r], gp.Ord(u) * take[r, "two", u]) <= gp.Sum(
        earlier[u, r], gp.Ord(u) * take[r, "one", u]
    )

    return gp.Model(
        m,
        "linear_to_program",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.FEASIBILITY,
    )


def solve(coefficients: list[int]) -> gp.Model:
    """Add lines until there is a program."""
    for lines in count(1):
        model = build_model(coefficients, lines)
        model.solve(solver="CPLEX")
        if model.status != gp.ModelStatus.IntegerInfeasible:
            return model


def get_program(model: gp.Model) -> list[tuple[str, ...]]:
    """Return the operands of each line. One operand means a change of the sign."""
    chosen = {
        (line, operand): value
        for (line, operand, value), x in model.container["take"].toDict().items()
        if x > 0.5
    }
    return [
        tuple(chosen[line, s] for s in ("one", "two") if (line, s) in chosen)
        for line in model.container["r"].toList()
    ]


def main(name: str = "l2p1") -> None:
    coefficients = load(name)
    model = solve(coefficients)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")
    print("Function:", " + ".join(f"{c} p{i}" for i, c in enumerate(coefficients, 1)))
    program = get_program(model)
    print(f"Lines: {len(program)}")
    for number, operands in enumerate(program, start=1):
        right = " + ".join(operands) if len(operands) == 2 else f"-{operands[0]}"
        print(f"x{number} = {right}")


if __name__ == "__main__":
    main(*sys.argv[1:])
