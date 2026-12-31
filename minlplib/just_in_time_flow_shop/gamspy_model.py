"""Just-in-time flow shop: how many machines to buy for each stage of production."""

import sys

import gamspy as gp

from minlplib.just_in_time_flow_shop.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Batches that one machine per stage would finish in a unit of time
    base_rate = data.share.div(data.unit_time).div(data.batch, axis=0)
    # Cost of all batches of a product with one machine per stage
    batches = data.demand / data.batch
    delay = data.delay_cost.mul(batches, axis=0) / base_rate

    # Sets
    p = gp.Set(m, "p", records=data.demand.index, description="products")
    s = gp.Set(m, "s", records=data.machine_cost.index, description="stages in order")

    # Parameters
    rate = gp.Parameter(
        m,
        "rate",
        domain=[p, s],
        records=base_rate,
        uels_on_axes=True,
        description="batches of product p in a unit of time for each machine",
    )
    delay_cost = gp.Parameter(
        m,
        "delay_cost",
        domain=s,
        records=delay.sum(),
        description="cost of the time at stage s with one machine",
    )
    imbalance_cost = gp.Parameter(
        m,
        "imbalance_cost",
        domain=[p, s],
        records=data.imbalance_cost,
        uels_on_axes=True,
        description="cost of different rates at stage s and the next one",
    )
    machine_cost = gp.Parameter(
        m,
        "machine_cost",
        domain=s,
        records=data.machine_cost,
        description="price of a machine",
    )
    machine_resource = gp.Parameter(
        m,
        "machine_resource",
        domain=s,
        records=data.machine_resource,
        description="resource that a machine needs",
    )

    # Variables
    machines = gp.Variable(
        m, "machines", type="integer", domain=s, description="number of machines"
    )
    slowness = gp.Variable(
        m,
        "slowness",
        type="positive",
        domain=s,
        description="time compared with a stage of one machine",
    )
    imbalance = gp.Variable(
        m,
        "imbalance",
        type="positive",
        domain=[p, s],
        description="difference between the rates at stage s and the next one",
    )
    machines.lo[s] = 1

    # Equations
    # With n machines, a stage needs at least 1/n of the time.
    speed = gp.Equation(m, "speed", domain=s, description="more machines are faster")
    speed[s] = slowness[s] * machines[s] >= 1

    budget = gp.Equation(m, "budget", description="the machines are affordable")
    budget[...] = gp.Sum(s, machine_cost[s] * machines[s]) <= data.budget

    resource = gp.Equation(m, "resource", description="the machines have their needs")
    resource[...] = gp.Sum(s, machine_resource[s] * machines[s]) <= data.resource

    difference = rate[p, s] * machines[s] - rate[p, s.lead(1)] * machines[s.lead(1)]
    faster = gp.Equation(
        m, "faster", domain=[p, s], description="stage s is faster than the next one"
    )
    faster[p, s].where[~s.last] = imbalance[p, s] >= difference
    slower = gp.Equation(
        m, "slower", domain=[p, s], description="stage s is slower than the next one"
    )
    slower[p, s].where[~s.last] = imbalance[p, s] >= -difference

    return gp.Model(
        m,
        "just_in_time_flow_shop",
        equations=m.getEquations(),
        problem="MIQCP",
        sense="min",
        objective=gp.Sum(s, delay_cost[s] * slowness[s])
        + gp.Sum([p, s], imbalance_cost[p, s] * imbalance[p, s])
        + gp.Sum(s, machine_cost[s] * machines[s]),
    )


def solve(model: gp.Model) -> None:
    model.solve(solver="cplex", options=gp.Options(relative_optimality_gap=0))


def main() -> None:
    model = build_model(load())
    solve(model)

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No optimum found: {model.status.name}")

    print(f"Total cost: {model.objective_value:,.2f}")
    for stage, machines in model.container["machines"].toDict().items():
        print(f"Machines at stage {stage}: {machines:.0f}")


if __name__ == "__main__":
    main()
