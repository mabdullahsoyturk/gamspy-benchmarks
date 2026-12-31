"""Split people into groups in which they have as little in common as possible."""

import math
import sys

import gamspy as gp
import pandas as pd

from miplib.balanced_groups.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    # People with the same attributes are the same for the model.
    types = data.people.value_counts().reset_index()
    types.index = [f"t{number}" for number in range(1, len(types) + 1)]
    values = types.drop(columns="count").stack()
    size, larger = divmod(len(data.people), data.groups)

    # Sets
    g = gp.Set(m, "g", records=range(1, data.groups + 1), description="groups")
    t = gp.Set(m, "t", records=types.index, description="types of people")
    a = gp.Set(m, "a", records=types.columns.drop("count"), description="attributes")
    v = gp.Set(m, "v", records=sorted(set(values)), description="values")
    has = gp.Set(
        m,
        "has",
        domain=[t, a, v],
        records=values.reset_index(),
        description="people of this type have this value of the attribute",
    )
    possible = gp.Set(m, "possible", domain=[a, v], description="values of attributes")
    possible[a, v] = gp.Sum(has[t, a, v], 1)
    k = gp.Set(
        m,
        "k",
        records=[f"k{number}" for number in range(1, size + 1)],
        description="number of others in the group",
    )

    # Parameters
    number = gp.Parameter(
        m, "number", domain=t, records=types["count"], description="people of a type"
    )
    group_size = gp.Parameter(m, "group_size", domain=g, description="people in it")
    group_size[g] = size + gp.Number(1).where[gp.Ord(g) > data.groups - larger]

    # Variables
    assign = gp.Variable(
        m,
        "assign",
        type="integer",
        domain=[g, t],
        description="number of people of this type in the group",
    )
    assign.up[g, t] = number[t]
    pairs = gp.Variable(
        m,
        "pairs",
        type="positive",
        domain=[g, a, v],
        description="pairs in the group that both have this value",
    )

    # Equations
    all_people = gp.Equation(m, "all_people", domain=t, description="all have a group")
    all_people[t] = gp.Sum(g, assign[g, t]) == number[t]
    right_size = gp.Equation(m, "right_size", domain=g, description="size of a group")
    right_size[g] = gp.Sum(t, assign[g, t]) == group_size[g]
    # With n people, the k-th line is k * n - k * (k + 1) / 2. The largest one is
    # the number of pairs, which is n * (n - 1) / 2.
    count = gp.Equation(
        m, "count", domain=[g, a, v, k], description="number of pairs, line by line"
    )
    count[g, possible[a, v], k] = (
        pairs[g, a, v]
        >= gp.Ord(k) * gp.Sum(has[t, a, v], assign[g, t])
        - gp.Ord(k) * (gp.Ord(k) + 1) / 2
    )

    return gp.Model(
        m,
        "balanced_groups",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        # Each pair counts for both people.
        objective=2 * gp.Sum([g, possible[a, v]], pairs[g, a, v]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an even number, so a gap below 2 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=1.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_groups(model: gp.Model, data: Data) -> pd.Series:
    """Return the group of each person."""
    assign = model.container["assign"].toDense().round().astype(int)
    names = data.people.value_counts().index
    result = pd.Series(0, index=data.people.index)
    for t, values in enumerate(names):
        same = (data.people == list(values)).all(axis=1)
        groups = [g + 1 for g in range(data.groups) for _ in range(assign[g, t])]
        result[same] = groups
    return result


def main(name: str = "assign1-5-8") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Overlap: {model.objective_value:.0f}")
    print(f"Lower bound: {2 * math.ceil(model.objective_estimation / 2 - 1e-6)}")
    groups = get_groups(model, data)
    for group, people in groups.groupby(groups):
        print(f"\nGroup {group}")
        print(data.people.loc[people.index].to_string())


if __name__ == "__main__":
    main(*sys.argv[1:])
