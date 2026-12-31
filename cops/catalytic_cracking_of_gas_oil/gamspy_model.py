"""Catalytic cracking of gas oil: find the speeds of reactions from measurements."""

import sys

import gamspy as gp

from cops.catalytic_cracking_of_gas_oil.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    # Interval i lasts from time point i to time point i + 1.
    i = gp.Set(m, "i", records=range(data.intervals + 1), description="time points")
    c = gp.Set(
        m, "c", records=data.grid.to_end["point"], description="collocation points"
    )
    d = gp.Alias(m, "d", alias_with=c)
    s = gp.Set(m, "s", records=data.start.index, description="substances")
    r = gp.Set(
        m,
        "r",
        records=["to gasoline", "from gasoline", "to other"],
        description="reactions",
    )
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
    at_start = gp.Parameter(
        m,
        "at_start",
        domain=s,
        records=data.start,
        description="amount of substance s at time 0",
    )
    measured = gp.Parameter(
        m,
        "measured",
        domain=[k, s],
        records=data.measured,
        description="amount of substance s in measurement k",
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
    rate = gp.Variable(
        m, "rate", type="positive", domain=r, description="rate of reaction r"
    )
    amount = gp.Variable(
        m, "amount", domain=[i, s], description="amount of substance s at time i"
    )
    slope = gp.Variable(
        m,
        "slope",
        domain=[i, c, s],
        description="change of substance s over time, at point c of interval i",
    )
    amount.fx["0", s] = at_start[s]

    # Equations
    def inside(substance):
        """Amount of the substance at point c of interval i."""
        return amount[i, substance] + gp.Sum(d, to_point[c, d] * slope[i, d, substance])

    lose_oil = gp.Equation(
        m,
        "lose_oil",
        domain=[i, c],
        description="gas oil turns into gasoline and other substances",
    )
    lose_oil[i, c].where[~i.last] = slope[i, c, "gas oil"] == -(
        rate["to gasoline"] + rate["to other"]
    ) * gp.math.sqr(inside("gas oil"))

    make_gasoline = gp.Equation(
        m,
        "make_gasoline",
        domain=[i, c],
        description="gasoline comes from gas oil and turns into other substances",
    )
    make_gasoline[i, c].where[~i.last] = slope[i, c, "gasoline"] == rate[
        "to gasoline"
    ] * gp.math.sqr(inside("gas oil")) - rate["from gasoline"] * inside("gasoline")

    connect = gp.Equation(
        m,
        "connect",
        domain=[i, s],
        description="an interval starts with the amounts at the end of the last one",
    )
    connect[i, s].where[~i.last] = amount[i + 1, s] == amount[i, s] + gp.Sum(
        c, to_end[c] * slope[i, c, s]
    )

    computed = gp.Sum(
        taken[k, i],
        amount[i, s] + gp.Sum(c, to_time[k, c] * slope[i, c, s]),
    )
    return gp.Model(
        m,
        "catalytic_cracking_of_gas_oil",
        equations=[lose_oil, make_gasoline, connect],
        problem="NLP",
        sense="min",
        objective=gp.Sum([k, s], gp.math.sqr(computed - measured[k, s])),
    )


def main(intervals: str = "80") -> None:
    model = build_model(load(intervals))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {intervals} intervals: {model.status.name}")

    print(f"{intervals} intervals: squared error {model.objective_value:.6g}")
    for reaction, rate in model.container["rate"].toDict().items():
        print(f"Rate {reaction}: {rate:.4f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
