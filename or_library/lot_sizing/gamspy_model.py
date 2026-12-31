"""Lot sizing: plan when to produce how much of each product on one machine."""

import sys

import gamspy as gp

from or_library.lot_sizing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.products["product"], description="products")
    t = gp.Set(m, "t", records=data.demand["period"].unique(), description="periods")
    later = gp.Alias(m, "later", t)

    # Parameters
    def add_parameter(name: str, description: str) -> gp.Parameter:
        records = data.products[["product", name]]
        return gp.Parameter(m, name, domain=i, records=records, description=description)

    unit_time = add_parameter("unit_time", "machine time for one unit")
    holding_cost = add_parameter("holding_cost", "cost to store a unit for a period")
    setup_time = add_parameter("setup_time", "machine time for a setup")
    setup_cost = add_parameter("setup_cost", "cost of a setup")
    demand = gp.Parameter(
        m,
        "demand",
        domain=[i, t],
        records=data.demand,
        description="units that customers need in a period",
    )
    # More than this is impossible or useless.
    most = gp.Parameter(
        m, "most", domain=[i, t], description="largest amount to produce in a period"
    )
    most[i, t] = gp.math.Min(
        (data.capacity - setup_time[i]) / unit_time[i],
        gp.Sum(later.where[later.val >= t.val], demand[i, later]),
    )

    # Variables
    setup = gp.Variable(
        m,
        "setup",
        type="binary",
        domain=[i, t],
        description="1 if the machine is set up for product i in period t",
    )
    produce = gp.Variable(
        m,
        "produce",
        type="positive",
        domain=[i, t],
        description="units of product i made in period t",
    )
    stock = gp.Variable(
        m,
        "stock",
        type="positive",
        domain=[i, t],
        description="units of product i left at the end of period t",
    )

    # Equations
    balance = gp.Equation(
        m, "balance", domain=[i, t], description="meet the demand in every period"
    )
    # There is no stock before the first period: stock[i, t - 1] is zero there.
    balance[i, t] = stock[i, t - 1] + produce[i, t] == demand[i, t] + stock[i, t]
    limit_time = gp.Equation(
        m, "limit_time", domain=t, description="the machine has limited time"
    )
    limit_time[t] = (
        gp.Sum(i, unit_time[i] * produce[i, t] + setup_time[i] * setup[i, t])
        <= data.capacity
    )
    need_setup = gp.Equation(
        m, "need_setup", domain=[i, t], description="no production without a setup"
    )
    need_setup[i, t] = produce[i, t] <= most[i, t] * setup[i, t]
    # Follows from the other rules, but helps the solver.
    use_stock = gp.Equation(
        m, "use_stock", domain=[i, t], description="without a setup, use the stock"
    )
    use_stock[i, t].where[demand[i, t] > 0] = stock[i, t - 1] >= demand[i, t] * (
        1 - setup[i, t]
    )

    return gp.Model(
        m,
        "lots",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum(
            [i, t], setup_cost[i] * setup[i, t] + holding_cost[i] * stock[i, t]
        ),
    )


def get_plan(model: gp.Model) -> dict[tuple[int, int], float]:
    """Return the units to produce, for each product and period with a setup."""
    produce = model.container["produce"].toDict()
    return {
        (int(i), int(t)): produce.get((i, t), 0.0)
        for (i, t), value in model.container["setup"].toDict().items()
        if value > 0.5
    }


def main(name: str = "example") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    plan = get_plan(model)
    print(f"{name}: cost {model.objective_value:.1f}, {len(plan)} setups")
    for period in sorted({t for _, t in plan}):
        lots = [f"{plan[i, t]:.0f} of {i}" for i, t in sorted(plan) if t == period]
        print(f"  period {period}: {', '.join(lots)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
