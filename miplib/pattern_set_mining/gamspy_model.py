"""Find sets of features that many positive and few negative examples have."""

import sys

import gamspy as gp
import numpy as np

from miplib.pattern_set_mining.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    examples = np.vstack([data.positive, data.negative])
    absences = np.argwhere(~examples)

    # Sets
    k = gp.Set(m, "k", records=range(1, data.patterns + 1), description="patterns")
    i = gp.Set(
        m,
        "i",
        records=[f"i{number}" for number in range(1, examples.shape[1] + 1)],
        description="features",
    )
    e = gp.Set(
        m,
        "e",
        records=[f"e{number}" for number in range(1, len(examples) + 1)],
        description="examples, first the positive ones",
    )
    p = gp.Set(m, "p", domain=e, description="positive examples")
    p[e] = gp.Ord(e) <= len(data.positive)
    n = gp.Set(m, "n", domain=e, description="negative examples")
    n[e] = ~p[e]
    missing = gp.Set(
        m,
        "missing",
        domain=[e, i],
        records=[(f"e{row + 1}", f"i{column + 1}") for row, column in absences],
        description="the example doesn't have the feature",
    )

    # Parameters
    absent = gp.Parameter(m, "absent", domain=e, description="missing features")
    absent[e] = gp.Sum(missing[e, i], 1)

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[k, i],
        description="1 if the pattern has the feature",
    )
    match = gp.Variable(
        m,
        "match",
        type="binary",
        domain=[k, e],
        description="1 if the example has all features of the pattern",
    )
    covered = gp.Variable(
        m,
        "covered",
        type="binary",
        domain=e,
        description="1 if the example has all features of some pattern",
    )

    # Equations
    no_match = gp.Equation(
        m, "no_match", domain=[k, e], description="a match has no missing feature"
    )
    no_match[k, p[e]] = gp.Sum(missing[e, i], choose[k, i]) <= absent[e] * (
        1 - match[k, e]
    )
    is_match = gp.Equation(
        m, "is_match", domain=[k, e], description="without missing ones, it is a match"
    )
    is_match[k, n[e]] = match[k, e] + gp.Sum(missing[e, i], choose[k, i]) >= 1
    some_match = gp.Equation(
        m, "some_match", domain=e, description="only a match covers a positive example"
    )
    some_match[p[e]] = covered[e] <= gp.Sum(k, match[k, e])
    any_match = gp.Equation(
        m, "any_match", domain=[k, e], description="a match covers a negative example"
    )
    any_match[k, n[e]] = covered[e] >= match[k, e]

    return gp.Model(
        m,
        "pattern_set_mining",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=gp.Sum(p[e], covered[e]) - gp.Sum(n[e], covered[e]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_patterns(model: gp.Model) -> list[list[int]]:
    """Return the features of each pattern, starting from 1."""
    choose = model.container["choose"].toDense()
    return [(np.flatnonzero(row > 0.5) + 1).tolist() for row in choose]


def main(name: str = "hepatitis-k2", patterns: str = "1") -> None:
    data = load(name, int(patterns))
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Positive minus negative examples: {model.objective_value:.0f}")
    print(f"Upper bound: {model.objective_estimation:.1f}")
    for pattern in get_patterns(model):
        positive = data.positive[:, np.array(pattern, dtype=int) - 1].all(axis=1).sum()
        negative = data.negative[:, np.array(pattern, dtype=int) - 1].all(axis=1).sum()
        print(f"Pattern {pattern}: {positive} positive, {negative} negative")


if __name__ == "__main__":
    main(*sys.argv[1:])
