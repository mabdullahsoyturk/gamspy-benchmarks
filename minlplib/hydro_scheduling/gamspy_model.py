"""Hydro scheduling: use the water of a river when electricity is expensive.

The power is a product of two variables: the flow and the yield, which depends on the
water levels. We replace it by a linear function that is close to it near the last
solution. This gives a linear model that says which plants run. Then we solve the exact
model for these plants, and repeat this for a few rounds.
"""

import sys

import gamspy as gp
import pandas as pd

from minlplib.hydro_scheduling.data_loader import Data, load


def build_models(data: Data) -> tuple[gp.Model, gp.Model]:
    """Return the exact model and the linear one."""
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.plants.index, description="plants")
    j = gp.Alias(m, "j", i)
    t = gp.Set(m, "t", records=data.prices.index, description="hours")
    below = gp.Set(
        m,
        "below",
        domain=[i, j],
        records=[
            (plant, other)
            for plant, other in data.plants["flows_to"].items()
            if other in data.plants.index
        ],
        description="j gets the water of i",
    )

    # Parameters
    def of_plant(name: str, description: str) -> gp.Parameter:
        records = data.plants[name]
        return gp.Parameter(m, name, domain=i, records=records, description=description)

    base_yield = of_plant("base_yield", "MWh from a million m3")
    level_effect = of_plant("level_effect", "more yield for each meter of water")
    level_per_volume = of_plant("level_per_volume", "meters for a million m3")
    min_volume = of_plant("min_volume", "million m3")
    max_volume = of_plant("max_volume", "million m3")
    start_volume = of_plant("start_volume", "million m3")
    min_power = of_plant("min_power", "MW of a plant that runs")
    max_power = of_plant("max_power", "MW")
    min_flow = of_plant("min_flow", "million m3 in an hour of a plant that runs")
    max_flow = of_plant("max_flow", "million m3 in an hour")
    price = gp.Parameter(m, "price", domain=t, records=data.prices, description="MWh")
    inflow = gp.Parameter(
        m,
        "inflow",
        domain=[t, i],
        records=data.inflows,
        uels_on_axes=True,
        description="million m3 from outside",
    )

    # Variables
    def in_each_hour(
        name: str, description: str, kind: str = "positive"
    ) -> gp.Variable:
        return gp.Variable(m, name, kind, [i, t], description=description)

    run = in_each_hour("run", "1 if the plant runs", "binary")
    begin = in_each_hour("begin", "1 if the plant is switched on")
    power = in_each_hour("power", "MW")
    flow = in_each_hour("flow", "million m3 through the plant")
    spill = in_each_hour("spill", "million m3 past the plant")
    volume = in_each_hour("volume", "million m3 at the end of the hour")
    volume.lo[i, t] = min_volume[i]
    volume.up[i, t] = max_volume[i]
    volume.fx[i, t].where[t.last] = start_volume[i]

    # Equations
    balance = gp.Equation(m, "balance", domain=[i, t], description="water")
    balance[i, t] = volume[i, t] == (
        volume[i, t.lag(1)]
        + start_volume[i].where[t.first]
        + inflow[t, i]
        + gp.Sum(below[j, i], flow[j, t] + spill[j, t])
        - flow[i, t]
        - spill[i, t]
    )
    flow_low = gp.Equation(m, "flow_low", domain=[i, t])
    flow_low[i, t] = flow[i, t] >= min_flow[i] * run[i, t]
    flow_high = gp.Equation(m, "flow_high", domain=[i, t])
    flow_high[i, t] = flow[i, t] <= max_flow[i] * run[i, t]
    power_low = gp.Equation(m, "power_low", domain=[i, t])
    power_low[i, t] = power[i, t] >= min_power[i] * run[i, t]
    power_high = gp.Equation(m, "power_high", domain=[i, t])
    power_high[i, t] = power[i, t] <= max_power[i] * run[i, t]
    change = flow[i, t] - flow[i, t.lag(1)]
    ramp_up = gp.Equation(m, "ramp_up", domain=[i, t])
    ramp_up[i, t].where[~t.first] = change <= data.ramp * max_flow[i]
    ramp_down = gp.Equation(m, "ramp_down", domain=[i, t])
    ramp_down[i, t].where[~t.first] = change >= -data.ramp * max_flow[i]
    switch_on = gp.Equation(m, "switch_on", domain=[i, t])
    switch_on[i, t] = begin[i, t] >= run[i, t] - run[i, t.lag(1)]

    # The yield depends on the level of the reservoir and on that of the next one.
    rate = base_yield[i] + level_effect[i] * (
        level_per_volume[i] * volume[i, t]
        - gp.Sum(below[i, j], level_per_volume[j] * volume[j, t])
    )
    make_power = gp.Equation(m, "make_power", domain=[i, t], description="exact")
    make_power[i, t] = power[i, t] == rate * flow[i, t]

    # The linear model. The last term switches the constraint off for a plant that
    # doesn't run, because then the last flow says nothing.
    last_flow = gp.Parameter(m, "last_flow", domain=[i, t])
    last_rate = gp.Parameter(m, "last_rate", domain=[i, t])
    best_rate = gp.Parameter(m, "best_rate", domain=i, description="largest yield")
    best_rate[i] = base_yield[i] + level_effect[i] * (
        level_per_volume[i] * max_volume[i]
        - gp.Sum(below[i, j], level_per_volume[j] * min_volume[j])
    )
    near_last = gp.Equation(m, "near_last", domain=[i, t], description="linear power")
    near_last[i, t] = power[i, t] <= (
        last_rate[i, t] * flow[i, t]
        + last_flow[i, t] * (rate - last_rate[i, t])
        + last_flow[i, t] * best_rate[i] * (1 - run[i, t])
    )
    at_most = gp.Equation(m, "at_most", domain=[i, t], description="linear power")
    at_most[i, t] = power[i, t] <= best_rate[i] * flow[i, t]

    profit = gp.Sum(
        [i, t],
        price[t] * power[i, t] - data.start_cost * max_power[i] * begin[i, t],
    )
    shared = [balance, flow_low, flow_high, power_low, power_high]
    shared += [ramp_up, ramp_down, switch_on]
    exact = gp.Model(
        m,
        "hydro_scheduling",
        equations=[*shared, make_power],
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MAX,
        objective=profit,
    )
    linear = gp.Model(
        m,
        "hydro_scheduling_linear",
        equations=[*shared, near_last, at_most],
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=profit,
    )
    # The first round uses the yields at the start.
    volume.l[i, t] = start_volume[i]
    return exact, linear


def solve(exact: gp.Model, linear: gp.Model, rounds: int = 5) -> list[float]:
    """Solve in rounds, and return the profit of each one.

    The solution of the best round is in the variables afterwards.
    """
    m = exact.container
    i, j, t = m["i"], m["j"], m["t"]
    run, flow, volume = m["run"], m["flow"], m["volume"]
    last_flow, last_rate = m["last_flow"], m["last_rate"]

    def solve_exact(plan: pd.DataFrame) -> float:
        """Find the best flows for the plants that run in this plan."""
        run.setRecords(plan)
        run.fx[i, t] = gp.math.Round(run.l[i, t])
        exact.solve(solver="SBB")
        run.lo[i, t] = 0
        run.up[i, t] = 1
        return exact.objective_value

    plans = []
    profits = []
    for _ in range(rounds):
        last_flow[i, t] = flow.l[i, t]
        last_rate[i, t] = m["base_yield"][i] + m["level_effect"][i] * (
            m["level_per_volume"][i] * volume.l[i, t]
            - gp.Sum(m["below"][i, j], m["level_per_volume"][j] * volume.l[j, t])
        )
        options = gp.Options(relative_optimality_gap=1e-6, threads=4)
        linear.solve(solver="CPLEX", options=options)
        plans.append(run.records)
        profits.append(solve_exact(run.records))
    best = max(range(rounds), key=profits.__getitem__)
    if best < rounds - 1:
        solve_exact(plans[best])
    return profits


def main() -> None:
    exact, linear = build_models(load(*sys.argv[1:]))
    solve(exact, linear)

    if exact.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {exact.status.name}")

    print(f"Profit: {exact.objective_value:,.2f}")
    m = exact.container
    run, power = m["run"].toDict(), m["power"].toDict()
    for plant in m["i"].toList():
        hours = [t for (i, t), value in run.items() if i == plant and value > 0.5]
        energy = sum(value for (i, _), value in power.items() if i == plant)
        print(f"plant {plant}: runs {len(hours)} hours and makes {energy:,.0f} MWh")


if __name__ == "__main__":
    main()
