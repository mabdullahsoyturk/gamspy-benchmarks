"""Pump configuration: connect pumps in series and in parallel at the lowest cost."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.pump_configuration.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.pumps.index, description="types of pumps")

    # Parameters
    (
        fixed_cost,
        power_cost,
        most_power,
        power_a,
        power_b,
        power_c,
        pressure_a,
        pressure_b,
        pressure_c,
    ) = (
        gp.Parameter(m, name, domain=i, records=data.pumps[name])
        for name in data.pumps.columns
    )

    # Variables
    use = gp.Variable(
        m, "use", type="binary", domain=i, description="1 if the type is used"
    )
    lines = gp.Variable(
        m, "lines", type="integer", domain=i, description="lines in parallel"
    )
    in_series = gp.Variable(
        m, "in_series", type="integer", domain=i, description="pumps in a line"
    )
    speed = gp.Variable(
        m, "speed", type="positive", domain=i, description="part of the full speed"
    )
    flow = gp.Variable(m, "flow", type="positive", domain=i, description="of a line")
    pressure = gp.Variable(
        m, "pressure", type="positive", domain=i, description="that a pump adds"
    )
    pump_power = gp.Variable(
        m, "pump_power", type="positive", domain=i, description="of a pump"
    )
    lines.up[i] = data.most_lines
    in_series.up[i] = data.most_in_series
    speed.up[i] = 1
    flow.up[i] = data.flow
    pressure.up[i] = data.pressure
    pump_power.up[i] = most_power[i]

    # Start
    use.l[i] = 1
    lines.l[i] = 1
    in_series.l[i] = 1
    speed.l[i] = 1
    flow.l[i] = data.flow / len(data.pumps)
    pressure.l[i] = data.pressure

    # Equations
    find_power = gp.Equation(
        m, "find_power", domain=i, description="power depends on speed and flow"
    )
    find_power[i] = pump_power[i] == (
        power_a[i] * gp.math.power(speed[i], 3)
        + power_b[i] * gp.math.sqr(speed[i]) * flow[i]
        - power_c[i] * speed[i] * gp.math.sqr(flow[i])
    )
    find_pressure = gp.Equation(
        m, "find_pressure", domain=i, description="pressure depends on speed and flow"
    )
    find_pressure[i] = pressure[i] == (
        pressure_a[i] * gp.math.sqr(speed[i])
        + pressure_b[i] * speed[i] * flow[i]
        - pressure_c[i] * gp.math.sqr(flow[i])
    )
    all_flow = gp.Equation(m, "all_flow", description="the lines move the whole flow")
    all_flow[...] = gp.Sum(i, flow[i] * lines[i]) == data.flow
    all_pressure = gp.Equation(
        m, "all_pressure", domain=i, description="each line adds the whole pressure"
    )
    all_pressure[i] = pressure[i] * in_series[i] == data.pressure * use[i]

    at_least_one = gp.Equation(
        m, "at_least_one", domain=i, description="a type that is used has a line"
    )
    at_least_one[i] = lines[i] >= use[i]

    # A type that isn't used has no pumps, no speed and no flow.
    def limit(name: str) -> gp.Equation:
        return gp.Equation(m, name, domain=i, description="0 if it isn't used")

    limit_lines = limit("limit_lines")
    limit_lines[i] = lines[i] <= data.most_lines * use[i]
    limit_series = limit("limit_series")
    limit_series[i] = in_series[i] <= data.most_in_series * use[i]
    limit_speed = limit("limit_speed")
    limit_speed[i] = speed[i] <= use[i]
    limit_flow = limit("limit_flow")
    limit_flow[i] = flow[i] <= data.flow * use[i]
    limit_pressure = limit("limit_pressure")
    limit_pressure[i] = pressure[i] <= data.pressure * use[i]
    limit_power = limit("limit_power")
    limit_power[i] = pump_power[i] <= most_power[i] * use[i]

    # Objective
    cost = gp.Sum(
        i, (fixed_cost[i] + power_cost[i] * pump_power[i]) * lines[i] * in_series[i]
    )
    return gp.Model(
        m,
        "pump_configuration",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=cost,
    )


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve(options=gp.Options(relative_optimality_gap=0))

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:,.2f}")
    names = ["lines", "in_series", "flow", "speed", "pressure", "pump_power"]
    table = pd.DataFrame({name: model.container[name].toDict() for name in names})
    table["speed"] *= data.full_speed
    print(table.round(2).to_string())


if __name__ == "__main__":
    main()
