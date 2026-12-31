"""Periodic scheduling: repeat the same schedule of a plant with several stages."""

import sys

import gamspy as gp

from minlplib.periodic_scheduling.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.products.index, description="products")
    j = gp.Alias(m, "j", i)
    k = gp.Set(m, "k", records=data.max_rate.columns, description="stages")
    pair = gp.Set(m, "pair", domain=[i, j], description="different products")
    pair[i, j] = i.ord != j.ord

    # Parameters
    price = gp.Parameter(
        m, "price", domain=i, records=data.products["price"], description="of one kg"
    )
    demand = gp.Parameter(
        m,
        "demand",
        domain=i,
        records=data.products["demand"],
        description="least kg to sell in an hour",
    )
    max_rate = gp.Parameter(
        m,
        "max_rate",
        domain=[i, k],
        records=data.max_rate,
        uels_on_axes=True,
        description="most kg in an hour",
    )
    changeover = gp.Parameter(
        m,
        "changeover",
        domain=[k, i, j],
        records=data.changeover,
        description="hours to clean the stage between the products i and j",
    )
    changeover_cost = gp.Parameter(
        m,
        "changeover_cost",
        domain=i,
        records=data.changeover_cost,
        description="for each hour after product i",
    )

    # Variables
    follows = gp.Variable(
        m,
        "follows",
        type="binary",
        domain=[k, i, j],
        description="1 if j comes right after i",
    )
    last = gp.Variable(
        m,
        "last",
        type="binary",
        domain=[k, i],
        description="1 if i is the last product that starts in the cycle",
    )
    cycle = gp.Variable(m, "cycle", description="hours until the schedule repeats")
    cycle.lo[...] = data.min_cycle
    cycle.up[...] = data.max_cycle
    start = gp.Variable(m, "start", type="positive", domain=[i, k])
    duration = gp.Variable(m, "duration", type="positive", domain=[i, k])
    rate = gp.Variable(m, "rate", domain=[i, k], description="kg made in an hour")
    rate.lo[i, k] = demand[i]
    rate.up[i, k] = max_rate[i, k]
    sales = gp.Variable(m, "sales", domain=i, description="kg sold in an hour")
    sales.lo[i] = demand[i]
    sales.up[i] = gp.Smin(k, max_rate[i, k])
    surplus = gp.Variable(
        m,
        "surplus",
        type="positive",
        domain=[i, k],
        description="most kg that a stage is ahead of the next one",
    )
    deficit = gp.Variable(
        m,
        "deficit",
        type="positive",
        domain=[i, k],
        description="most kg that a stage is behind the next one",
    )

    # Equations: order of the products
    one_after = gp.Equation(m, "one_after", domain=[k, i])
    one_after[k, i] = gp.Sum(pair[i, j], follows[k, i, j]) == 1
    one_before = gp.Equation(m, "one_before", domain=[k, j])
    one_before[k, j] = gp.Sum(pair[i, j], follows[k, i, j]) == 1
    one_last = gp.Equation(m, "one_last", domain=k)
    one_last[k] = gp.Sum(i, last[k, i]) == 1

    # Equations: times
    end = start[i, k] + duration[i, k]
    ready = (
        end + changeover[k, i, j] - data.max_cycle * (1 - follows[k, i, j])
    )  # j can start then, if it follows i
    wait = gp.Equation(
        m, "wait", domain=[k, i, j], description="for the product before"
    )
    wait[k, pair[i, j]] = start[j, k] >= ready - data.max_cycle * last[k, i]
    wait_next = gp.Equation(
        m,
        "wait_next",
        domain=[k, i, j],
        description="the next cycle also has to wait for the product before",
    )
    wait_next[k, pair[i, j]] = start[j, k] + cycle >= ready
    fill_cycle = gp.Equation(
        m, "fill_cycle", domain=k, description="the stage is never idle"
    )
    fill_cycle[k] = cycle == gp.Sum(i, duration[i, k]) + gp.Sum(
        pair[i, j], changeover[k, i, j] * follows[k, i, j]
    )
    start_in_cycle = gp.Equation(m, "start_in_cycle", domain=[i, k])
    start_in_cycle[i, k] = start[i, k] <= cycle
    # The schedule is a circle, so we can choose where it starts.
    start.fx[i, k].where[i.first & k.first] = 0

    # Equations: amounts
    make_sales = gp.Equation(
        m, "make_sales", domain=[i, k], description="each stage makes what is sold"
    )
    make_sales[i, k] = rate[i, k] * duration[i, k] == sales[i] * cycle

    # A stage is ahead or behind the most when one of the two stages starts or ends.
    between = ~k.last
    start_later = start[i, k.lead(1)] - start[i, k]
    end_later = start_later + duration[i, k.lead(1)] - duration[i, k]
    ahead_at_start = gp.Equation(m, "ahead_at_start", domain=[i, k])
    ahead_at_start[i, k].where[between] = surplus[i, k] >= rate[i, k] * start_later
    ahead_at_end = gp.Equation(m, "ahead_at_end", domain=[i, k])
    ahead_at_end[i, k].where[between] = surplus[i, k] >= rate[i, k.lead(1)] * end_later
    behind_at_start = gp.Equation(m, "behind_at_start", domain=[i, k])
    behind_at_start[i, k].where[between] = (
        deficit[i, k] >= -rate[i, k.lead(1)] * start_later
    )
    behind_at_end = gp.Equation(m, "behind_at_end", domain=[i, k])
    behind_at_end[i, k].where[between] = deficit[i, k] >= -rate[i, k] * end_later

    # Objective: profit in an hour
    income = gp.Sum(i, price[i] * sales[i])
    cleaning = gp.Sum(
        [k, pair[i, j]],
        changeover_cost[i] * changeover[k, i, j] * follows[k, i, j],
    )
    tanks = data.tank_cost * gp.Sum([i, k], surplus[i, k] + deficit[i, k])
    average_stock = gp.Sum(
        gp.Domain(i, k).where[k.last], sales[i] * (cycle - duration[i, k]) / 2
    )
    model = gp.Model(
        m,
        "periodic_scheduling",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MAX,
        objective=income
        - (cleaning + tanks) / cycle
        - data.storage_cost * average_stock,
    )

    # Starting point
    cycle.l[...] = (data.min_cycle + data.max_cycle) / 2
    sales.l[i] = demand[i]
    rate.l[i, k] = max_rate[i, k]
    duration.l[i, k] = sales.l[i] * cycle.l / rate.l[i, k]
    return model


def solve(model: gp.Model) -> None:
    model.solve(solver="SBB", options=gp.Options(relative_optimality_gap=1e-6))


def main() -> None:
    model = build_model(load(*sys.argv[1:]))
    solve(model)

    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    m = model.container
    print(f"Profit in an hour: {model.objective_value:.3f}")
    print(f"Hours in a cycle: {m['cycle'].toValue():.2f}")
    start, duration = m["start"].toDict(), m["duration"].toDict()
    for i, k in sorted(start, key=lambda key: (key[1], start[key])):
        begin = start[i, k]
        print(f"stage {k}: {i} from {begin:.1f} to {begin + duration[i, k]:.1f}")


if __name__ == "__main__":
    main()
