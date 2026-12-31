"""Catalyst mixing: mix two catalysts in a tube to get the most of a product."""

import sys

import gamspy as gp

from cops.catalyst_mixing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(
        m,
        "i",
        records=range(data.intervals + 1),
        description="places along the tube; interval i starts at place i",
    )
    c = gp.Set(
        m,
        "c",
        records=data.grid.to_end["point"],
        description="collocation points in each interval",
    )
    d = gp.Alias(m, "d", alias_with=c)
    s = gp.Set(
        m,
        "s",
        records=["raw", "middle"],
        description="raw material, and the substance between it and the product",
    )

    # Parameters
    to_point = gp.Parameter(
        m,
        "to_point",
        domain=[c, d],
        records=data.grid.to_point,
        description="weight of the slope at d in the increase up to point c",
    )
    to_end = gp.Parameter(
        m,
        "to_end",
        domain=c,
        records=data.grid.to_end,
        description="weight of the slope at c in the increase over the interval",
    )

    # Variables
    amount = gp.Variable(
        m, "amount", domain=[i, s], description="amount of substance s at place i"
    )
    slope = gp.Variable(
        m,
        "slope",
        domain=[i, c, s],
        description="change of substance s along the tube, at point c of interval i",
    )
    mix = gp.Variable(
        m,
        "mix",
        type="positive",
        domain=[i, c],
        description="share of the first catalyst at point c of interval i",
    )
    mix.up[i, c] = 1
    amount.l[i, "raw"] = 1
    amount.fx["0", "raw"] = 1
    amount.fx["0", "middle"] = 0

    # Equations
    def inside(substance):
        """Amount of the substance at point c of interval i."""
        return amount[i, substance] + gp.Sum(d, to_point[c, d] * slope[i, d, substance])

    # The first catalyst turns the raw material into the middle substance, and back.
    forth = mix[i, c] * (inside("raw") - data.back * inside("middle"))

    use_raw = gp.Equation(
        m, "use_raw", domain=[i, c], description="change of the raw material"
    )
    use_raw[i, c].where[~i.last] = slope[i, c, "raw"] == -forth

    # The second catalyst turns the middle substance into the product.
    use_middle = gp.Equation(
        m, "use_middle", domain=[i, c], description="change of the middle substance"
    )
    use_middle[i, c].where[~i.last] = slope[i, c, "middle"] == forth - (
        1 - mix[i, c]
    ) * inside("middle")

    connect = gp.Equation(
        m,
        "connect",
        domain=[i, s],
        description="an interval starts with the amounts at the end of the last one",
    )
    connect[i, s].where[~i.last] = amount[i + 1, s] == amount[i, s] + gp.Sum(
        c, to_end[c] * slope[i, c, s]
    )

    # What is left at the end is not turned into the product. The report subtracts 1, so
    # that the objective is the amount of the product with a minus sign.
    left = gp.Sum(gp.Domain(i, s).where[i.last], amount[i, s])

    return gp.Model(
        m,
        "catalyst_mixing",
        equations=[use_raw, use_middle, connect],
        problem="NLP",
        sense="min",
        objective=left - 1,
    )


def main(intervals: str = "80") -> None:
    model = build_model(load(intervals))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {intervals} intervals: {model.status.name}")

    print(f"{intervals} intervals: objective {model.objective_value:.6g}")
    mix = model.container["mix"].toDense()
    for step in range(10):
        # The average of the points in the interval that contains this place
        share = mix[step * int(intervals) // 10].mean()
        print(f"{step * 10}% of the length: share of the first catalyst {share:.3f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
