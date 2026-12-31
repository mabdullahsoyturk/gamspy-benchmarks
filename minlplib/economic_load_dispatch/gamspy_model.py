"""Economic load dispatch: share the demand for power between running generators."""

import sys

import gamspy as gp

from minlplib.economic_load_dispatch.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    g = gp.Set(m, "g", records=data.generators.index, description="generators")
    h = gp.Alias(m, "h", g)

    # Parameters
    def parameter(name, column, description):
        records = data.generators[column]
        return gp.Parameter(m, name, domain=g, records=records, description=description)

    lower = parameter("lower", "lower", "least power of generator g")
    upper = parameter("upper", "upper", "most power of generator g")
    fixed_cost = parameter("fixed_cost", "fixed cost", "cost of running generator g")
    linear_cost = parameter("linear_cost", "linear cost", "cost of each MW")
    quadratic_cost = parameter("quadratic_cost", "quadratic cost", "cost of each MW^2")
    linear_loss = parameter("linear_loss", "linear loss", "loss for each MW")
    quadratic_loss = gp.Parameter(
        m,
        "quadratic_loss",
        domain=[g, h],
        records=data.loss,
        uels_on_axes=True,
        description="loss for the product of the power of generators g and h",
    )

    # Variables
    power = gp.Variable(m, "power", domain=g, description="power of generator g in MW")
    power.lo[g] = lower[g]
    power.up[g] = upper[g]

    # Equations
    loss = (
        data.fixed_loss
        + gp.Sum(g, linear_loss[g] * power[g])
        + gp.Sum([g, h], quadratic_loss[g, h] * power[g] * power[h])
    )
    enough_power = gp.Equation(
        m, "enough_power", description="the power covers the demand and the losses"
    )
    enough_power[...] = gp.Sum(g, power[g]) >= data.demand + loss

    cost = gp.Sum(
        g,
        fixed_cost[g]
        + linear_cost[g] * power[g]
        + quadratic_cost[g] * gp.math.sqr(power[g]),
    )
    return gp.Model(
        m,
        "economic_load_dispatch",
        equations=[enough_power],
        problem="QCP",
        sense="min",
        objective=cost,
    )


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve()

    # The model is convex, so every local optimum is also a global one.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found: {model.status.name}")

    power = model.container["power"].toDict()
    print(f"Cost: {model.objective_value:.6g}")
    for generator, level in power.items():
        print(f"{generator}: {level:.1f} MW")
    print(f"Losses: {sum(power.values()) - data.demand:.1f} MW")


if __name__ == "__main__":
    main()
