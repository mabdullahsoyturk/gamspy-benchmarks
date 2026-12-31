"""Stationary gas network validation, written in GAMSPy.

Decide the settings of the compressor stations of a gas network, so that it can carry
the given flows and all pressures stay within their limits.
"""

import math
import sys

import gamspy as gp
import numpy as np

from minlplib.gas_network_validation.data_loader import Data, load

# Properties of the gas. Pressures are in bar.
NORMAL_PRESSURE = 1.01325
# kg/m³ of an ideal gas at normal pressure and 0 °C, as in the published models. The
# GasLib files give a norm density of 0.785.
DENSITY = 0.8283804505392728
GAS_CONSTANT = NORMAL_PRESSURE * 1e5 / DENSITY  # times the temperature, J/kg
# The published equations of the pipes have this factor. The source gives no reason.
PIPE_FACTOR = 273.15 / 272.31
Z1, Z2 = 0.00290105486089, 8.55090012351e-06
EXPONENT = 0.2283950617283951  # (kappa - 1) / kappa, for kappa = 1.296
EFFICIENCY = 0.8  # of the compressors
MAX_SPEED = 50  # m/s
KG_PER_SECOND = DENSITY / 3.6  # for a flow of 1000 m³ per hour


def compressibility(pressure):
    """Return the factor by which the gas differs from an ideal gas."""
    return 1 - Z1 * pressure + Z2 * pressure * pressure


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    nodes, pipes, stations = data.nodes, data.pipes, data.stations
    limits = data.compressor

    # Sets
    i = gp.Set(m, "i", records=nodes.index, description="nodes")
    j = gp.Alias(m, "j", i)
    a = gp.Set(m, "a", records=pipes.index, description="pipes")
    c = gp.Set(m, "c", records=stations.index, description="compressor stations")
    pipe = gp.Set(
        m, "pipe", [a, i, j], records=pipes[["start", "end"]].reset_index().to_numpy()
    )
    station = gp.Set(
        m,
        "station",
        [c, i, j],
        records=stations[["start", "end"]].reset_index().to_numpy(),
    )

    # Parameters
    supply = gp.Parameter(m, "supply", domain=i, records=nodes["supply"])
    mean_pressure = (nodes["low"].min() + nodes["high"].max()) / 2
    friction = (2 * np.log10(pipes["diameter"] / pipes["roughness"]) + 1.138) ** -2
    area = math.pi / 4 * pipes["diameter"] ** 2
    gas = GAS_CONSTANT * PIPE_FACTOR
    # Loss of squared pressure (bar²) for a flow of 1000 m³ per hour
    loss = gp.Parameter(
        m,
        "loss",
        domain=a,
        records=friction
        * pipes["length"]
        / pipes["diameter"]
        * gas
        * compressibility(mean_pressure)
        * (KG_PER_SECOND / area) ** 2
        / 1e10,
    )
    # Speed (m/s) for a flow of 1000 m³ per hour at a pressure of 1 bar
    speed = gp.Parameter(m, "speed", domain=a, records=KG_PER_SECOND / area * gas / 1e5)
    # Power (kW) for a flow of 1000 m³ per hour, before the factor for the ratio
    power_factor = (
        KG_PER_SECOND
        * GAS_CONSTANT
        * limits["compressibility"]
        / EXPONENT
        / EFFICIENCY
        / 1000
    )
    low = gp.Parameter(m, "low", domain=c, records=stations["low"])
    high = gp.Parameter(m, "high", domain=c, records=stations["high"])

    # Variables
    pressure = gp.Variable(m, "pressure", domain=i)
    pressure.lo[i] = gp.Parameter(m, "lowest", domain=i, records=nodes["low"])
    pressure.up[i] = gp.Parameter(m, "highest", domain=i, records=nodes["high"])
    pressure.l[i] = mean_pressure
    flow = gp.Variable(m, "flow", domain=a)
    flow.lo[a] = -data.max_flow
    flow.up[a] = data.max_flow
    on = gp.Variable(m, "on", type="binary", domain=c)
    bypass = gp.Variable(m, "bypass", type="binary", domain=c)
    raised = gp.Variable(m, "raised", type="positive", domain=c)
    passed = gp.Variable(m, "passed", domain=c)
    power = gp.Variable(m, "power", type="positive", domain=c)

    # Flows
    balance = gp.Equation(m, "balance", domain=i)
    balance[i] = supply[i] + gp.Sum(pipe[a, j, i], flow[a]) + gp.Sum(
        station[c, j, i], raised[c] + passed[c]
    ) == gp.Sum(pipe[a, i, j], flow[a]) + gp.Sum(
        station[c, i, j], raised[c] + passed[c]
    )
    pressure_loss = gp.Equation(m, "pressure_loss", domain=a)
    pressure_loss[a] = gp.Sum(
        pipe[a, i, j], gp.math.sqr(pressure[i]) - gp.math.sqr(pressure[j])
    ) == loss[a] * gp.math.sign_power(flow[a], 2)

    # The speed limit holds at both ends of a pipe, in both directions
    forward = gp.Equation(m, "forward", domain=[a, i])
    backward = gp.Equation(m, "backward", domain=[a, i])
    ends = gp.Sum(pipe[a, i, j], 1) + gp.Sum(pipe[a, j, i], 1)
    now = speed[a] * flow[a] * compressibility(pressure[i])
    forward[a, i].where[ends] = now <= MAX_SPEED * pressure[i]
    backward[a, i].where[ends] = now >= -MAX_SPEED * pressure[i]

    # A station is closed, open without a compressor, or raises the pressure
    one_mode = gp.Equation(m, "one_mode", domain=c)
    one_mode[c] = on[c] + bypass[c] <= 1
    pass_up = gp.Equation(m, "pass_up", domain=c)
    pass_up[c] = passed[c] <= data.max_flow * bypass[c]
    pass_down = gp.Equation(m, "pass_down", domain=c)
    pass_down[c] = passed[c] >= -data.max_flow * bypass[c]
    before = gp.Sum(station[c, i, j], pressure[i])
    after = gp.Sum(station[c, i, j], pressure[j])
    span = nodes["high"].max() - nodes["low"].min()
    same_up = gp.Equation(m, "same_up", domain=c)
    same_up[c] = after - before <= span * (1 - bypass[c])
    same_down = gp.Equation(m, "same_down", domain=c)
    same_down[c] = after - before >= -span * (1 - bypass[c])

    # Limits of a running compressor
    top = nodes["high"].max()
    first_pressure = gp.Equation(m, "first_pressure", domain=c)
    first_pressure[c] = before >= low[c] * on[c]
    last_pressure = gp.Equation(m, "last_pressure", domain=c)
    last_pressure[c] = after <= high[c] + (top - high[c]) * (1 - on[c])
    min_ratio = gp.Equation(m, "min_ratio", domain=c)
    min_ratio[c] = after >= limits["min_ratio"] * (before - top * (1 - on[c]))
    max_ratio = gp.Equation(m, "max_ratio", domain=c)
    max_ratio[c] = after <= limits["max_ratio"] * before + top * (1 - on[c])
    max_raised = gp.Equation(m, "max_raised", domain=c)
    max_raised[c] = raised[c] <= limits["max_flow"] * on[c]
    min_rate = gp.Equation(m, "min_rate", domain=c)
    min_rate[c] = raised[c] >= limits["min_flow_rate"] * (before - top * (1 - on[c]))
    max_rate = gp.Equation(m, "max_rate", domain=c)
    max_rate[c] = raised[c] <= limits["max_flow_rate"] * before
    surge = gp.Equation(m, "surge", domain=c)
    surge[c] = (
        raised[c]
        >= limits["surge_after"] * (after - top * (1 - on[c]))
        - limits["surge_before"] * before
    )
    power_use = gp.Equation(m, "power_use", domain=c)
    power_use[c] = power[c] == power_factor * raised[c] * (
        gp.math.rpower(after / before, EXPONENT) - 1
    )
    min_power = gp.Equation(m, "min_power", domain=c)
    min_power[c] = power[c] >= limits["min_power"] * on[c]
    max_power = gp.Equation(m, "max_power", domain=c)
    max_power[c] = power[c] <= limits["max_power"] * on[c]

    return gp.Model(
        m,
        "gas_network_validation",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.FEASIBILITY,
    )


def main() -> None:
    model = build_model(load(sys.argv[1] if len(sys.argv) > 1 else "GasLib-40"))
    model.solve(solver="SBB")
    if model.status not in (
        gp.ModelStatus.OptimalGlobal,
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.Integer,
    ):
        sys.exit(f"No solution found: {model.status.name}")

    m = model.container
    print("The network can carry these flows.")
    for name in m["c"].toList():
        if m["on"].toDict()[name] > 0.5:
            print(f"{name} raises the pressure")


if __name__ == "__main__":
    main()
