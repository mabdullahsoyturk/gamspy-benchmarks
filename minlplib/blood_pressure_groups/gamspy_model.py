"""Blood pressure groups: the normal distributions that explain the data best."""

import math
import sys

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.blood_pressure_groups.data_loader import Data, load

STARTS = 20


def build_model(data: Data, start: pd.DataFrame) -> gp.Model:
    """Build the model. The start has one row for each group."""
    m = gp.Container()

    # Sets
    i = gp.Set(
        m,
        "i",
        records=[str(pressure) for pressure in data.people.index],
        description="measured blood pressures",
    )
    g = gp.Set(m, "g", records=list(start.index), description="groups")

    # Parameters
    pressure = gp.Parameter(
        m,
        "pressure",
        domain=i,
        records=[(str(pressure), pressure) for pressure in data.people.index],
        description="blood pressure",
    )
    people = gp.Parameter(
        m,
        "people",
        domain=i,
        records=[(str(pressure), count) for pressure, count in data.people.items()],
        description="people with this blood pressure",
    )

    # Variables
    share = gp.Variable(m, "share", domain=g, description="part of the people")
    share.lo[g] = data.smallest_share
    mean = gp.Variable(m, "mean", domain=g, description="mean of the group")
    deviation = gp.Variable(
        m, "deviation", domain=g, description="standard deviation of the group"
    )
    deviation.lo[g] = data.smallest_deviation
    for variable in (share, mean, deviation):
        values = gp.Parameter(
            m, f"{variable.name}_start", domain=g, records=start[variable.name]
        )
        variable.l[g] = values[g]

    # Equations
    everyone = gp.Equation(m, "everyone", description="each person is in a group")
    everyone[...] = gp.Sum(g, share[g]) == 1
    order = gp.Equation(m, "order", domain=g, description="the groups are sorted")
    order[g].where[~g.last] = mean[g] <= mean[g + 1]

    # Objective: logarithm of the likelihood of the data
    density = gp.Sum(
        g,
        share[g]
        / (deviation[g] * math.sqrt(2 * math.pi))
        * gp.math.exp(-gp.math.sqr((pressure[i] - mean[g]) / deviation[g]) / 2),
    )
    likelihood = gp.Sum(i.where[people[i] > 0], people[i] * gp.math.log(density))

    return gp.Model(
        m,
        "blood_pressure_groups",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MAX,
        objective=likelihood,
    )


def choose_starts(data: Data, count: int) -> list[pd.DataFrame]:
    """Choose random means and standard deviations, always the same ones."""
    random = np.random.default_rng(0)
    pressures = data.people.index
    names = [f"group-{number + 1}" for number in range(data.groups)]
    return [
        pd.DataFrame(
            {
                "share": 1 / data.groups,
                "mean": np.sort(
                    random.uniform(pressures.min(), pressures.max(), data.groups)
                ),
                "deviation": random.uniform(5, 40, data.groups),
            },
            index=names,
        )
        for _ in range(count)
    ]


def solve(data: Data, starts: list[pd.DataFrame]) -> gp.Model:
    """Solve the model from each start and return it with the best solution."""
    models = [build_model(data, start) for start in starts]
    for model in models:
        model.solve()
    solved = [
        model
        for model in models
        if model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    ]
    if not solved:
        sys.exit("No optimal solution found")
    return max(solved, key=lambda model: model.objective_value)


def main() -> None:
    data = load()
    model = solve(data, choose_starts(data, STARTS))

    print(f"Logarithm of the likelihood: {model.objective_value:,.4f}")
    columns = ["share", "mean", "deviation"]
    print(pd.DataFrame({name: model.container[name].toDict() for name in columns}))


if __name__ == "__main__":
    main()
