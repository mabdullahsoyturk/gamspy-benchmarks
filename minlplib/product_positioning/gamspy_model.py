"""Product positioning: choose the features of a new product to win customers."""

import sys

import gamspy as gp

from minlplib.product_positioning.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.revenue.index, description="customers")
    j = gp.Set(m, "j", records=data.products.index, description="products on sale")
    k = gp.Set(m, "k", records=data.features.index, description="features")
    r = gp.Set(m, "r", records=data.limits.index, description="limits")

    # Parameters
    revenue = gp.Parameter(
        m, "revenue", domain=i, records=data.revenue, description="from the customer"
    )
    ideal = gp.Parameter(
        m,
        "ideal",
        domain=[i, k],
        records=data.ideal,
        uels_on_axes=True,
        description="what the customer wants",
    )
    weight = gp.Parameter(
        m,
        "weight",
        domain=[i, k],
        records=data.weight,
        uels_on_axes=True,
        description="how much the feature matters to the customer",
    )
    existing = gp.Parameter(
        m,
        "existing",
        domain=[j, k],
        records=data.products,
        uels_on_axes=True,
        description="features of the products on sale",
    )
    lower = gp.Parameter(
        m, "lower", domain=k, records=data.features["lower"], description="limit"
    )
    upper = gp.Parameter(
        m, "upper", domain=k, records=data.features["upper"], description="limit"
    )
    cost = gp.Parameter(
        m, "cost", domain=k, records=data.features["cost"], description="of a feature"
    )
    square_cost = gp.Parameter(
        m,
        "square_cost",
        domain=k,
        records=data.features["square_cost"],
        description="cost for the square of a feature",
    )
    factor = gp.Parameter(
        m,
        "factor",
        domain=[r, k],
        records=data.limits[data.features.index],
        uels_on_axes=True,
        description="factor of the feature in the limit",
    )
    most = gp.Parameter(
        m, "most", domain=r, records=data.limits["most"], description="limit of the sum"
    )
    # Distance to the best product on sale, and to the worst possible new product
    best = gp.Parameter(m, "best", domain=i, description="least distance on sale")
    best[i] = gp.Smin(
        j, gp.Sum(k, weight[i, k] * gp.math.sqr(existing[j, k] - ideal[i, k]))
    )
    worst = gp.Parameter(m, "worst", domain=i, description="largest possible distance")
    worst[i] = gp.Sum(
        k,
        weight[i, k]
        * gp.math.sqr(gp.math.Max(ideal[i, k] - lower[k], upper[k] - ideal[i, k])),
    )

    # Variables
    feature = gp.Variable(m, "feature", domain=k, description="of the new product")
    buy = gp.Variable(
        m, "buy", type="binary", domain=i, description="1 if the customer buys it"
    )
    feature.lo[k] = lower[k]
    feature.up[k] = upper[k]

    # Equations
    closer = gp.Equation(
        m, "closer", domain=i, description="a customer buys the closest product"
    )
    closer[i] = gp.Sum(k, weight[i, k] * gp.math.sqr(feature[k] - ideal[i, k])) <= best[
        i
    ] + (worst[i] - best[i]) * (1 - buy[i])
    limit = gp.Equation(m, "limit", domain=r, description="limits on sums of features")
    limit[r] = gp.Sum(k, factor[r, k] * feature[k]) <= most[r]

    # Objective
    profit = gp.Sum(i, revenue[i] * buy[i]) - gp.Sum(
        k, cost[k] * feature[k] + square_cost[k] * gp.math.sqr(feature[k])
    )
    return gp.Model(
        m,
        "product_positioning",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MAX,
        objective=profit,
    )


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Profit: {model.objective_value:.5f}")
    for name, amount in model.container["feature"].toDict().items():
        print(f"{name}: {amount:.3f}")
    buy = model.container["buy"].toDict()
    print("Customers:", ", ".join(name for name in buy if buy[name] > 0.5))


if __name__ == "__main__":
    main()
