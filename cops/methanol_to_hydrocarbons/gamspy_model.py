"""Methanol to hydrocarbons: find the rates of reactions from measurements."""

import sys

import gamspy as gp

from cops.methanol_to_hydrocarbons.data_loader import Data, load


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
    r = gp.Set(m, "r", records=range(1, 6), description="reactions")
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

    # The solver starts from rates of 1 and amounts that don't change. Starting from
    # zeros is not possible, because the equations below would divide by zero.
    rate.l[r] = 1
    amount.l[i, s] = at_start[s]

    # Equations
    def inside(substance):
        """Amount of the substance at point c of interval i."""
        return amount[i, substance] + gp.Sum(d, to_point[c, d] * slope[i, d, substance])

    oxygenates, olefins = inside("oxygenates"), inside("olefins")
    # All three equations divide by this term.
    divisor = (rate["2"] + rate["5"]) * oxygenates + olefins

    lose_oxygenates = gp.Equation(
        m,
        "lose_oxygenates",
        domain=[i, c],
        description="methanol and similar molecules turn into other substances",
    )
    lose_oxygenates[i, c].where[~i.last] = slope[i, c, "oxygenates"] == -oxygenates * (
        2 * rate["2"] - rate["1"] * olefins / divisor + rate["3"] + rate["4"]
    )

    make_olefins = gp.Equation(
        m,
        "make_olefins",
        domain=[i, c],
        description="olefins are made and used up",
    )
    make_olefins[i, c].where[~i.last] = slope[i, c, "olefins"] == oxygenates * (
        rate["1"] * (rate["2"] * oxygenates - olefins) / divisor + rate["3"]
    )

    make_others = gp.Equation(
        m,
        "make_others",
        domain=[i, c],
        description="other hydrocarbons are made",
    )
    make_others[i, c].where[~i.last] = slope[i, c, "others"] == oxygenates * (
        rate["1"] * (olefins + rate["5"] * oxygenates) / divisor + rate["4"]
    )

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
        "methanol_to_hydrocarbons",
        equations=[lose_oxygenates, make_olefins, make_others, connect],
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
        print(f"Reaction {reaction}: rate {rate:.4f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
