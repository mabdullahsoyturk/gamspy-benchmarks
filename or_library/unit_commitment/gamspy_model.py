"""Unit commitment: choose which power plants run in each hour, and how much."""

import sys

import gamspy as gp
import pandas as pd

from or_library.unit_commitment.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.thermal["unit"], description="thermal units")
    t = gp.Set(m, "t", records=data.demand["hour"], description="hours")
    s = gp.Alias(m, "s", t)

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=t, records=data.demand, description="power needed"
    )

    def add_parameter(name: str, description: str) -> gp.Parameter:
        records = data.thermal[["unit", name]]
        return gp.Parameter(m, name, domain=i, records=records, description=description)

    quadratic = add_parameter("quadratic", "cost for the square of the power")
    linear = add_parameter("linear", "cost per unit of power")
    constant = add_parameter("constant", "cost for each hour that a unit is on")
    start_cost = add_parameter("start_cost", "cost of a start")
    min_power = add_parameter("min_power", "smallest power of a unit that is on")
    max_power = add_parameter("max_power", "largest power")
    min_up = add_parameter("min_up", "a unit stays on for at least this many hours")
    min_down = add_parameter("min_down", "a unit stays off for at least so many hours")
    ramp_up = add_parameter("ramp_up", "largest increase of the power in an hour")
    ramp_down = add_parameter("ramp_down", "largest decrease of the power in an hour")
    first_power = add_parameter("power", "power before the first hour")
    status = add_parameter(
        "status", "hours that a unit was on before the first hour, negative if off"
    )

    # Variables
    on = gp.Variable(
        m, "on", type="binary", domain=[i, t], description="1 if a unit is on"
    )
    start = gp.Variable(
        m, "start", type="binary", domain=[i, t], description="1 if a unit starts"
    )
    stop = gp.Variable(
        m, "stop", type="binary", domain=[i, t], description="1 if a unit stops"
    )
    produce = gp.Variable(
        m, "produce", type="positive", domain=[i, t], description="power of a unit"
    )
    square_cost = gp.Variable(
        m,
        "square_cost",
        type="positive",
        domain=[i, t],
        description="quadratic part of the cost",
    )
    # At first, a unit may have to stay on or off because of the hours before.
    on.lo[i, t].where[(status[i] > 0) & (t.val <= min_up[i] - status[i])] = 1
    on.up[i, t].where[(status[i] < 0) & (t.val <= min_down[i] + status[i])] = 0

    # The hour before: a variable, or known data in the first hour.
    on_before = on[i, t - 1] + (status[i] > 0).where[t.val == 1]
    power_before = produce[i, t - 1] + first_power[i].where[t.val == 1]

    # Equations
    switch = gp.Equation(
        m, "switch", domain=[i, t], description="a unit changes by a start or a stop"
    )
    switch[i, t] = on[i, t] - on_before == start[i, t] - stop[i, t]
    stay_on = gp.Equation(
        m, "stay_on", domain=[i, t], description="a unit that started stays on"
    )
    stay_on[i, t] = (
        gp.Sum(s.where[(s.val <= t.val) & (s.val > t.val - min_up[i])], start[i, s])
        <= on[i, t]
    )
    stay_off = gp.Equation(
        m, "stay_off", domain=[i, t], description="a unit that stopped stays off"
    )
    stay_off[i, t] = (
        gp.Sum(s.where[(s.val <= t.val) & (s.val > t.val - min_down[i])], stop[i, s])
        <= 1 - on[i, t]
    )
    lowest = gp.Equation(m, "lowest", domain=[i, t], description="smallest power")
    lowest[i, t] = produce[i, t] >= min_power[i] * on[i, t]
    highest = gp.Equation(m, "highest", domain=[i, t], description="largest power")
    highest[i, t] = produce[i, t] <= max_power[i] * on[i, t]
    increase = gp.Equation(
        m, "increase", domain=[i, t], description="limits for ramps and starts"
    )
    increase[i, t] = produce[i, t] - power_before <= (
        ramp_up[i] * on_before + min_power[i] * start[i, t]
    )
    decrease = gp.Equation(
        m, "decrease", domain=[i, t], description="limits for ramps and stops"
    )
    decrease[i, t] = power_before - produce[i, t] <= (
        ramp_down[i] * on[i, t] + min_power[i] * stop[i, t]
    )
    # With on = 1, this is the usual quadratic cost. Multiplying by the variable gives a
    # much better lower bound when the solver lets it be a fraction.
    define_cost = gp.Equation(
        m, "define_cost", domain=[i, t], description="quadratic part of the cost"
    )
    define_cost[i, t] = (
        quadratic[i] * gp.math.sqr(produce[i, t]) <= square_cost[i, t] * on[i, t]
    )
    meet_demand = gp.Equation(m, "meet_demand", domain=t, description="power needed")
    power = gp.Sum(i, produce[i, t])
    if len(data.hydro):
        power += add_hydro(m, t, data.hydro, data.inflow)
    meet_demand[t] = power == demand[t]

    return gp.Model(
        m,
        "commitment",
        equations=m.getEquations(),
        problem="MIQCP",
        sense="min",
        objective=gp.Sum(
            [i, t],
            square_cost[i, t]
            + linear[i] * produce[i, t]
            + constant[i] * on[i, t]
            + start_cost[i] * start[i, t],
        ),
    )


def add_hydro(m: gp.Container, t: gp.Set, hydro: pd.DataFrame, inflow: pd.DataFrame):
    """Add the hydro units to the container, and return their power in hour t."""
    h = gp.Set(m, "h", records=hydro["unit"], description="hydro units")

    def add_parameter(name: str, description: str) -> gp.Parameter:
        records = hydro[["unit", name]]
        return gp.Parameter(m, name, domain=h, records=records, description=description)

    efficiency = add_parameter("efficiency", "power for one unit of water")
    max_flow = add_parameter("max_flow", "largest amount of water for power")
    max_spill = add_parameter("max_spill", "largest amount of water to spill")
    first_volume = add_parameter("volume", "water before the first hour")
    min_volume = add_parameter("min_volume", "smallest amount of water in the basin")
    max_volume = add_parameter("max_volume", "largest amount of water in the basin")
    water_in = gp.Parameter(
        m, "water_in", domain=[h, t], records=inflow, description="new water"
    )

    flow = gp.Variable(
        m, "flow", type="positive", domain=[h, t], description="water for power"
    )
    spill = gp.Variable(
        m, "spill", type="positive", domain=[h, t], description="water without use"
    )
    volume = gp.Variable(
        m, "stored", domain=[h, t], description="water at the end of the hour"
    )
    flow.up[h, t] = max_flow[h]
    spill.up[h, t] = max_spill[h]
    volume.lo[h, t] = min_volume[h]
    volume.up[h, t] = max_volume[h]

    keep_water = gp.Equation(
        m, "keep_water", domain=[h, t], description="water balance of a basin"
    )
    volume_before = volume[h, t - 1] + first_volume[h].where[t.val == 1]
    keep_water[h, t] = volume[h, t] == (
        volume_before + water_in[h, t] - flow[h, t] - spill[h, t]
    )
    return gp.Sum(h, efficiency[h] * flow[h, t])


def get_schedule(model: gp.Model) -> dict[tuple[int, int], float]:
    """Return the power for each thermal unit and hour in which it is on."""
    produce = model.container["produce"].toDict()
    return {
        (int(i), int(t)): produce.get((i, t), 0.0)
        for (i, t), value in model.container["on"].toDict().items()
        if value > 0.5
    }


def main(name: str = "10_0_1_w") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: cost {model.objective_value:.0f}")
    schedule = get_schedule(model)
    for unit in sorted({i for i, _ in schedule}):
        hours = [t for i, t in sorted(schedule) if i == unit]
        total = sum(schedule[unit, t] for t in hours)
        print(f"  unit {unit}: {total:.0f} in {len(hours)} hours, {show(hours)}")


def show(hours: list[int]) -> str:
    """Return the hours as ranges, such as 1-5, 9-24."""
    starts = [t for t in hours if t - 1 not in hours]
    ends = [t for t in hours if t + 1 not in hours]
    return ", ".join(f"{a}-{b}" for a, b in zip(starts, ends, strict=True))


if __name__ == "__main__":
    main(*sys.argv[1:])
