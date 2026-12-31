"""Multiply two matrices with few multiplications of numbers."""

import sys
from itertools import product
from math import ceil, log10

import gamspy as gp
import numpy as np

from miplib.fast_matrix_multiplication.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    entries, columns = data.size**2, data.multiplications

    # Sets
    i = gp.Set(m, "i", records=range(entries), description="numbers in a matrix")
    j = gp.Alias(m, "j", alias_with=i)
    k = gp.Alias(m, "k", alias_with=i)
    e = gp.Alias(m, "e", alias_with=i)
    r = gp.Set(m, "r", records=range(columns), description="multiplications")
    q = gp.Alias(m, "q", alias_with=r)
    f = gp.Set(m, "f", records=["U", "V", "W"], description="factor matrices")
    same = gp.Set(
        m,
        "same",
        domain=[f, r, q],
        records=data.same_column,
        description="column r of the factor is column q of U",
    )
    part = gp.Set(
        m,
        "part",
        domain=[f, i, j, k, e],
        description="U has the number of i, V the one of j, and W the one of k",
    )
    part["U", i, j, k, i] = True
    part["V", i, j, k, j] = True
    part["W", i, j, k, k] = True
    g = gp.Set(m, "g", records=range(8), description="signs of three numbers")

    # Parameters
    tensor = gp.Parameter(
        m,
        "tensor",
        domain=[i, j, k],
        records=data.tensor.assign(value=1),
        description="1 if the product of i and j is a part of k",
    )
    signs = np.array(list(product([1, -1], repeat=3)))
    sign = gp.Parameter(m, "sign", domain=[g, f], records=signs)
    # An error must cost more than all numbers in the factors together.
    penalty = 10 ** ceil(log10(3 * entries * columns))

    # Variables
    plus = gp.Variable(
        m, "plus", type="binary", domain=[i, r], description="1 if U has a 1 here"
    )
    minus = gp.Variable(
        m, "minus", type="binary", domain=[i, r], description="1 if U has a -1 here"
    )
    value = gp.Variable(
        m, "value", domain=[i, j, k, r], description="product U[i, r] V[j, r] W[k, r]"
    )
    error = gp.Variable(
        m,
        "error",
        type="positive",
        domain=[i, j, k],
        description="distance from the tensor",
    )

    # Equations
    used = plus[i, r] + minus[i, r]
    one_sign = gp.Equation(m, "one_sign", domain=[i, r], description="1, 0 or -1")
    one_sign[i, r] = used <= 1

    # The number of a factor that belongs to i, j or k and to column r.
    number = [part[f, i, j, k, e], same[f, r, q]]
    not_zero = gp.Sum(number, plus[e, q] + minus[e, q])
    most = gp.Equation(
        m,
        "most",
        domain=[f, i, j, k, r],
        description="the product is at most 0 if a number is 0",
    )
    most[f, i, j, k, r] = value[i, j, k, r] <= not_zero
    least = gp.Equation(
        m,
        "least",
        domain=[f, i, j, k, r],
        description="the product is at least 0 if a number is 0",
    )
    least[f, i, j, k, r] = value[i, j, k, r] >= -not_zero
    # This sum is 3 if the three numbers have exactly the signs g, otherwise at most 2.
    match = gp.Sum([f, *number], sign[g, f] * (plus[e, q] - minus[e, q]))
    result = gp.Product(f, sign[g, f])
    is_plus = gp.Equation(
        m,
        "is_plus",
        domain=[i, j, k, r, g],
        description="the product is 1 if the signs give 1",
    )
    is_plus[i, j, k, r, g].where[result > 0] = value[i, j, k, r] >= match - 2
    is_minus = gp.Equation(
        m,
        "is_minus",
        domain=[i, j, k, r, g],
        description="the product is -1 if the signs give -1",
    )
    is_minus[i, j, k, r, g].where[result < 0] = value[i, j, k, r] <= 2 - match

    difference = gp.Sum(r, value[i, j, k, r]) - tensor[i, j, k]
    above = gp.Equation(m, "above", domain=[i, j, k], description="sum is too large")
    above[i, j, k] = error[i, j, k] >= difference
    below = gp.Equation(m, "below", domain=[i, j, k], description="sum is too small")
    below[i, j, k] = error[i, j, k] >= -difference

    column = gp.Equation(m, "column", domain=r, description="no column is zero")
    column[r] = gp.Sum(i, used) >= 1
    row = gp.Equation(m, "row", domain=i, description="no row is zero")
    row[i] = gp.Sum(r, used) >= 1
    # This holds for exact products with fewer than size**3 multiplications.
    enough = gp.Equation(m, "enough", description="enough entries are not zero")
    enough[...] = 3 * gp.Sum([i, r], used) >= 3 * data.size**3 + 1

    return gp.Model(
        m,
        "fast_matrix_multiplication",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        # All three factors have the same numbers as U, but in other columns.
        objective=penalty * gp.Sum([i, j, k], error[i, j, k])
        + 3 * gp.Sum([i, r], used),
    )


def solve(model: gp.Model) -> None:
    # The best objective value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(absolute_optimality_gap=0.99, relative_optimality_gap=0)
    model.solve(solver="CPLEX", options=options)


def get_factors(model: gp.Model, data: Data) -> dict[str, np.ndarray]:
    """Return the matrices U, V and W."""
    m = model.container
    u = np.rint(m["plus"].toDense() - m["minus"].toDense()).astype(int)
    return {
        factor: u[:, columns["same"]]
        for factor, columns in data.same_column.groupby("factor")
    }


def get_sum(numbers: np.ndarray, matrix: str, size: int) -> str:
    """Write a column of a factor as a sum of the numbers in a matrix."""
    terms = []
    for index in np.flatnonzero(numbers):
        row, column = divmod(int(index), size)
        # The numbers of the result C are counted by columns.
        place = f"{column + 1}{row + 1}" if matrix == "C" else f"{row + 1}{column + 1}"
        terms += ["-" if numbers[index] < 0 else "+", f"{matrix}{place}"]
    # The first plus isn't needed.
    return " ".join(terms).removeprefix("+ ")


def main(name: str = "fastxgemm-n2r7s4t1") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Objective value: {model.objective_value:.0f}")
    print(f"Errors: {model.container['error'].toDense().sum():.0f}")
    factors = get_factors(model, data)
    for r in range(data.multiplications):
        a, b, c = (
            get_sum(factors[factor][:, r], matrix, data.size)
            for factor, matrix in (("U", "A"), ("V", "B"), ("W", "C"))
        )
        print(f"({a}) * ({b}) is used in {c}")


if __name__ == "__main__":
    main(*sys.argv[1:])
