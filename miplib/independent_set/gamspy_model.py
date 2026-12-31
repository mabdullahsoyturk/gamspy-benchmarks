"""Find as many vertices of a code graph as possible with no edge between them."""

import sys

import gamspy as gp
import pandas as pd

from miplib.independent_set.data_loader import load


def build_model(data: pd.DataFrame) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data["sent"].unique(), description="words, the vertices")
    r = gp.Set(m, "r", records=data["received"].unique(), description="received words")
    can = gp.Set(
        m,
        "can",
        domain=[r, i],
        records=data,
        description="the received word can come from this word",
    )

    # Variables
    x = gp.Variable(
        m, "x", type="binary", domain=i, description="1 if the word is in the code"
    )

    # Equations
    # All words that can turn into the same word have an edge between each other.
    one = gp.Equation(
        m, "one", domain=r, description="at most one word of the code can turn into r"
    )
    one[r] = gp.Sum(can[r, i], x[i]) <= 1

    return gp.Model(
        m,
        "independent_set",
        equations=[one],
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=gp.Sum(i, x[i]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_words(model: gp.Model) -> list[str]:
    return [word for word, x in model.container["x"].toDict().items() if x > 0.5]


def main(name: str = "1dc.64") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")
    print(f"Words: {model.objective_value:.0f}")
    print(f"Upper bound: {model.objective_estimation:.1f}")
    print(", ".join(get_words(model)))


if __name__ == "__main__":
    main(*sys.argv[1:])
