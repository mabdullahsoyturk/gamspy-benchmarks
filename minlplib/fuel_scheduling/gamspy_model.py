"""Fuel scheduling: when to run a unit that burns oil from a tank."""

import sys

import gamspy as gp

from minlplib.fuel_scheduling.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    t = gp.Set(m, "t", records=data.demand.index, description="periods")

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=t, records=data.demand, description="demand in period t"
    )

    # Variables
    on = gp.Variable(
        m, "on", type="binary", domain=t, description="1 if the oil unit runs"
    )
    oil_power = gp.Variable(
        m,
        "oil_power",
        type="positive",
        domain=t,
        description="power of the oil unit in MW",
    )
    other_power = gp.Variable(
        m, "other_power", domain=t, description="power of the other units in MW"
    )
    burned = gp.Variable(
        m, "burned", type="positive", domain=t, description="oil burned in period t"
    )
    stock = gp.Variable(
        m,
        "stock",
        type="positive",
        domain=t,
        description="oil in the tank at the end of period t",
    )
    other_power.lo[t] = data.other_min
    other_power.up[t] = data.other_max
    stock.up[t] = data.tank_size
    stock.lo[t].where[t.last] = data.last_stock

    # Equations
    enough_power = gp.Equation(
        m, "enough_power", domain=t, description="the power covers the demand"
    )
    enough_power[t] = oil_power[t] + other_power[t] >= demand[t]

    lower_limit = gp.Equation(
        m, "lower_limit", domain=t, description="a running unit has a least power"
    )
    lower_limit[t] = oil_power[t] >= data.oil_unit_min * on[t]

    upper_limit = gp.Equation(
        m, "upper_limit", domain=t, description="only a running unit has power"
    )
    upper_limit[t] = oil_power[t] <= data.oil_unit_max * on[t]

    # The exact constraint is an equation, but then the model isn't convex. The README
    # explains why the inequality gives the same result.
    needed = (
        data.oil_fixed * on[t]
        + data.oil_linear * oil_power[t]
        + data.oil_quadratic * gp.math.sqr(oil_power[t])
    )
    oil_use = gp.Equation(
        m, "oil_use", domain=t, description="more power burns more oil"
    )
    oil_use[t] = burned[t] >= needed

    tank = gp.Equation(m, "tank", domain=t, description="stock of oil in the tank")
    before = data.first_stock * gp.Number(1).where[t.first] + stock[t - 1]
    tank[t] = stock[t] == before + data.delivery - burned[t]

    cost = gp.Sum(
        t,
        data.other_fixed
        + data.other_linear * other_power[t]
        + data.other_quadratic * gp.math.sqr(other_power[t]),
    )
    return gp.Model(
        m,
        "fuel_scheduling",
        equations=m.getEquations(),
        problem="MIQCP",
        sense="min",
        objective=cost,
    )


def main() -> None:
    model = build_model(load())
    model.solve(solver="cplex", options=gp.Options(relative_optimality_gap=0))
    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"Not solved to optimality: {model.status.name}")

    print(f"Cost: {model.objective_value:.6g}")
    other_power = model.container["other_power"].toDict()
    for period, power in model.container["oil_power"].toDict().items():
        print(f"{period}: oil {power:.1f} MW, others {other_power[period]:.1f} MW")


if __name__ == "__main__":
    main()
