"""Batch plant design with uncertain demand: choose the sizes of the equipment."""

import sys

import gamspy as gp

from minlplib.uncertain_batch_plant_design.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.size.index, description="products")
    j = gp.Set(m, "j", records=data.size.columns, description="stages")
    s = gp.Set(m, "s", records=data.demand.index, description="demand scenarios")

    # Parameters
    size = gp.Parameter(
        m,
        "size",
        domain=[i, j],
        records=data.size,
        uels_on_axes=True,
        description="liters of the stage for a kg of the product",
    )
    time = gp.Parameter(
        m,
        "time",
        domain=[i, j],
        records=data.time,
        uels_on_axes=True,
        description="hours of a batch in the stage",
    )
    price = gp.Parameter(
        m, "price", domain=i, records=data.price, description="of a kg"
    )
    demand = gp.Parameter(
        m,
        "demand",
        domain=[s, i],
        records=data.demand,
        uels_on_axes=True,
        description="kg that can be sold in the scenario",
    )
    weight = gp.Parameter(
        m,
        "weight",
        domain=s,
        records=data.weight,
        description="of the scenario in the expected revenue",
    )
    least_production = gp.Parameter(
        m, "least_production", domain=i, records=data.least_production, description="kg"
    )

    # Variables
    volume = gp.Variable(m, "volume", domain=j, description="liters of the equipment")
    volume.lo[j] = data.least_volume
    volume.up[j] = data.most_volume
    batch = gp.Variable(m, "batch", domain=i, description="kg in a batch")
    batch.lo[i] = data.least_volume / gp.Smax(j, size[i, j])
    production = gp.Variable(
        m, "production", domain=[i, s], description="kg made in the scenario"
    )
    production.lo[i, s] = least_production[i]
    production.up[i, s] = demand[s, i]

    # Equations
    fits = gp.Equation(
        m, "fits", domain=[i, j], description="a batch fits into the equipment"
    )
    fits[i, j] = volume[j] >= size[i, j] * batch[i]
    batches = production[i, s] / batch[i]
    if data.mixed:
        in_time = gp.Equation(
            m, "in_time", domain=[j, s], description="each stage finishes in time"
        )
        in_time[j, s] = gp.Sum(i, time[i, j] * batches) <= data.horizon
    else:
        in_time = gp.Equation(
            m, "in_time", domain=s, description="the slowest stages finish in time"
        )
        in_time[s] = gp.Sum(i, gp.Smax(j, time[i, j]) * batches) <= data.horizon

    # Objective
    cost = gp.Sum(j, data.cost_factor * volume[j] ** data.cost_exponent)
    revenue = gp.Sum([s, i], weight[s] * price[i] * production[i, s])
    return gp.Model(
        m,
        "uncertain_batch_plant_design",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=cost - revenue,
    )


def solve(model: gp.Model) -> None:
    # Start with the largest equipment and the batches that fit into it.
    m = model.container
    volume, batch, production = m["volume"], m["batch"], m["production"]
    i, j = batch.domain[0], volume.domain[0]
    volume.l[j] = volume.up[j]
    batch.l[i] = gp.Smin(j, volume.up[j] / m["size"][i, j])
    production.l[...] = production.lo[...]
    model.solve()


def main() -> None:
    model = build_model(load(sys.argv[1] if len(sys.argv) > 1 else "ex8_2_4b"))
    solve(model)

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost minus expected revenue: {model.objective_value:,.3f}")
    for stage, liters in model.container["volume"].toDict().items():
        print(f"{stage}: {liters:,.0f} liters")
    for product, kilograms in model.container["batch"].toDict().items():
        print(f"A batch of {product}: {kilograms:,.0f} kg")


if __name__ == "__main__":
    main()
