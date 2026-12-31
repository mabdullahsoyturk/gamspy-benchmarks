"""Batch plant design: the cheapest units that make all products in time."""

import math
import sys

import gamspy as gp

from minlplib.batch_plant_design.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    p = gp.Set(m, "p", records=data.demand.index, description="products")
    s = gp.Set(m, "s", records=data.stages.index, description="stages")
    n = gp.Set(
        m,
        "n",
        records=range(1, data.most_units + 1),
        description="possible numbers of units",
    )

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=p, records=data.demand, description="kg to make"
    )
    cost = gp.Parameter(
        m, "cost", domain=s, records=data.stages["cost"], description="cost factor"
    )
    cost_exponent = gp.Parameter(
        m,
        "cost_exponent",
        domain=s,
        records=data.stages["cost_exponent"],
        description="growth of the cost with the volume",
    )
    size_factor = gp.Parameter(
        m,
        "size_factor",
        domain=[p, s],
        records=data.size_factor,
        uels_on_axes=True,
        description="liters for a kg of the product",
    )
    hours = gp.Parameter(
        m,
        "hours",
        domain=[p, s],
        records=data.hours,
        uels_on_axes=True,
        description="hours for a batch",
    )

    # Variables. All but the choice are logarithms, which makes the model convex.
    log_volume = gp.Variable(m, "log_volume", domain=s, description="volume of a unit")
    log_volume.lo[s] = math.log(data.smallest_unit)
    log_volume.up[s] = math.log(data.largest_unit)
    log_batch = gp.Variable(m, "log_batch", domain=p, description="kg in a batch")
    log_cycle = gp.Variable(
        m, "log_cycle", domain=p, description="hours between two batches"
    )
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[s, n],
        description="the stage has n units",
    )
    log_units = gp.Sum(n, gp.math.log(n.val) * choose[s, n])

    # Equations
    one = gp.Equation(m, "one", domain=s, description="one number of units")
    one[s] = gp.Sum(n, choose[s, n]) == 1
    fit = gp.Equation(m, "fit", domain=[p, s], description="a batch fits into a unit")
    fit[p, s] = log_volume[s] >= gp.math.log(size_factor[p, s]) + log_batch[p]
    keep_up = gp.Equation(
        m, "keep_up", domain=[p, s], description="each stage is fast enough"
    )
    keep_up[p, s] = log_cycle[p] >= gp.math.log(hours[p, s]) - log_units[s]
    in_time = gp.Equation(m, "in_time", description="everything is made in time")
    in_time[...] = (
        gp.Sum(p, demand[p] * gp.math.exp(log_cycle[p] - log_batch[p])) <= data.horizon
    )

    return gp.Model(
        m,
        "batch_plant_design",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(
            s, cost[s] * gp.math.exp(log_units[s] + cost_exponent[s] * log_volume[s])
        ),
    )


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve()

    if model.status not in (
        gp.ModelStatus.Integer,
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.OptimalGlobal,
    ):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:,.2f}")
    m = model.container
    volume, batch, cycle = (
        {key: math.exp(value) for key, value in m[name].toDict().items()}
        for name in ("log_volume", "log_batch", "log_cycle")
    )
    for (stage, count), chosen in m["choose"].toDict().items():
        if chosen > 0.5:
            print(f"{stage}: {count} units with {volume[stage]:,.0f} liters")
    for product in data.demand.index:
        print(
            f"Product {product}: batches of {batch[product]:,.0f} kg, "
            f"one every {cycle[product]:.1f} hours"
        )


if __name__ == "__main__":
    main()
