"""Chance-constrained feed mix: the cheapest feed that is very likely good enough."""

import sys

import gamspy as gp

from minlplib.feed_mix.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    f = gp.Set(m, "f", records=data.price.index, description="feeds")
    n = gp.Set(m, "n", records=data.requirement.index, description="nutrients")

    # Parameters
    price = gp.Parameter(
        m, "price", domain=f, records=data.price, description="price of a ton of feed f"
    )
    requirement = gp.Parameter(
        m,
        "requirement",
        domain=n,
        records=data.requirement,
        description="least percentage of nutrient n in the mix",
    )
    mean = gp.Parameter(
        m,
        "mean",
        domain=[n, f],
        records=data.mean,
        uels_on_axes=True,
        description="average percentage of nutrient n in feed f",
    )
    variance = gp.Parameter(
        m,
        "variance",
        domain=[n, f],
        records=data.variance,
        uels_on_axes=True,
        description="variance of the percentage of nutrient n in feed f",
    )

    # Variables
    share = gp.Variable(
        m, "share", type="positive", domain=f, description="share of feed f in the mix"
    )
    share.l[f] = 1 / gp.Card(f)

    # Equations
    whole_mix = gp.Equation(m, "whole_mix", description="the shares add up to one")
    whole_mix[...] = gp.Sum(f, share[f]) == 1

    # The content of the mix is normally distributed. It meets the requirement with the
    # given probability if its average is at least z standard deviations higher.
    deviation = gp.math.sqrt(gp.Sum(f, variance[n, f] * gp.math.sqr(share[f])))
    enough_nutrients = gp.Equation(
        m,
        "enough_nutrients",
        domain=n,
        description="the mix very likely has enough of nutrient n",
    )
    enough_nutrients[n] = (
        gp.Sum(f, mean[n, f] * share[f]) - data.z * deviation >= requirement[n]
    )

    return gp.Model(
        m,
        "feed_mix",
        equations=[whole_mix, enough_nutrients],
        problem="NLP",
        sense="min",
        objective=gp.Sum(f, price[f] * share[f]),
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    # The model is convex, so every local optimum is also a global one.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found: {model.status.name}")

    print(f"Cost of a ton of feed: {model.objective_value:.6g}")
    for feed, share in model.container["share"].toDict().items():
        print(f"{feed}: {share:.2%}")


if __name__ == "__main__":
    main()
