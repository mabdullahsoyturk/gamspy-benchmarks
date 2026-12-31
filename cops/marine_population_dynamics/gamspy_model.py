"""Marine population dynamics: find how fast animals grow and die, from counts."""

import sys

import gamspy as gp

from cops.marine_population_dynamics.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    # Interval i lasts from time point i to time point i + 1.
    i = gp.Set(m, "i", records=range(data.intervals + 1), description="time points")
    c = gp.Set(
        m, "c", records=data.grid.to_end["point"], description="collocation points"
    )
    d = gp.Alias(m, "d", alias_with=c)
    s = gp.Set(m, "s", records=data.stages, description="stages of life, in order")
    k = gp.Set(
        m, "k", records=data.grid.interval_of["time"], description="measurements"
    )
    taken = gp.Set(
        m,
        "taken",
        domain=[k, i],
        records=data.grid.interval_of,
        description="measurement k is taken in interval i",
    )

    # Parameters
    measured = gp.Parameter(
        m,
        "measured",
        domain=[k, s],
        records=data.measured,
        description="number of animals in stage s in measurement k",
    )
    to_point = gp.Parameter(
        m,
        "to_point",
        domain=[c, d],
        records=data.grid.to_point,
        description="weight of the slope at d in the increase up to c",
    )
    to_end = gp.Parameter(
        m,
        "to_end",
        domain=c,
        records=data.grid.to_end,
        description="weight of the slope at c in the increase over the interval",
    )
    to_time = gp.Parameter(
        m,
        "to_time",
        domain=[k, c],
        records=data.grid.to_time,
        description="weight of the slope at c in the increase up to measurement k",
    )

    # Variables
    growth = gp.Variable(
        m,
        "growth",
        type="positive",
        domain=s,
        description="rate at which animals move from stage s to the next one",
    )
    death = gp.Variable(
        m,
        "death",
        type="positive",
        domain=s,
        description="rate at which animals die in stage s",
    )
    animals = gp.Variable(
        m, "animals", domain=[i, s], description="animals in stage s at time i"
    )
    slope = gp.Variable(
        m,
        "slope",
        domain=[i, c, s],
        description="change of the animals in stage s, at point c of interval i",
    )
    growth.fx[s].where[s.last] = 0

    # Equations
    change = gp.Equation(
        m,
        "change",
        domain=[i, c, s],
        description="animals arrive from the stage before, move on, or die",
    )
    here = animals[i, s] + gp.Sum(d, to_point[c, d] * slope[i, d, s])
    before = animals[i, s - 1] + gp.Sum(d, to_point[c, d] * slope[i, d, s - 1])
    change[i, c, s].where[~i.last] = (
        slope[i, c, s] == growth[s - 1] * before - (death[s] + growth[s]) * here
    )

    connect = gp.Equation(
        m,
        "connect",
        domain=[i, s],
        description="an interval starts with the animals at the end of the last one",
    )
    connect[i, s].where[~i.last] = animals[i + 1, s] == animals[i, s] + gp.Sum(
        c, to_end[c] * slope[i, c, s]
    )

    computed = gp.Sum(
        taken[k, i],
        animals[i, s] + gp.Sum(c, to_time[k, c] * slope[i, c, s]),
    )
    return gp.Model(
        m,
        "marine_population_dynamics",
        equations=[change, connect],
        problem="NLP",
        sense="min",
        objective=gp.Sum([k, s], gp.math.sqr(computed - measured[k, s])),
    )


def main(intervals: str = "60") -> None:
    model = build_model(load(intervals))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {intervals} intervals: {model.status.name}")

    print(f"{intervals} intervals: squared error {model.objective_value:.6g}")
    growth = model.container["growth"].toDense()
    death = model.container["death"].toDense()
    for stage, rates in enumerate(zip(growth, death, strict=True), start=1):
        print("Stage {}: growth {:.4f}, death {:.4f}".format(stage, *rates))


if __name__ == "__main__":
    main(*sys.argv[1:])
