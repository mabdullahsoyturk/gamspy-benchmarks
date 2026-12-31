"""Batch plant design with storage: choose units and tanks at the lowest cost."""

from math import exp, log

import gamspy as gp

from minlplib.batch_plant_storage.data_loader import Data, load

# How far the cost can be above the bound at the end
GAP = 1e-5
# Binary variables that are nearly 0 would make the bound too low.
TOLERANCES = {"epint": 0, "eprhs": 1e-9}
# Tangents of each curve at the start, and most rounds that can add one more
GRID = 12
ROUNDS = 15


def build_models(data: Data) -> tuple[gp.Model, gp.Model]:
    """Return the exact convex model, and a linear one with tangents instead of curves.

    A convex curve is above all of its tangents, so the linear model gives a bound.
    """
    m = gp.Container()
    ln = gp.math.log

    # Sets
    i = gp.Set(m, "i", records=data.demand.index, description="products")
    j = gp.Set(m, "j", records=data.time.columns, description="stages, in order")
    n = gp.Set(
        m,
        "n",
        records=[f"units-{number}" for number in range(1, data.most_units + 1)],
        description="numbers of units",
    )

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=i, records=data.demand, description="amount of a product"
    )
    size_factor = gp.Parameter(
        m,
        "size_factor",
        domain=[i, j],
        records=data.size_factor,
        uels_on_axes=True,
        description="volume for a unit of product",
    )
    time = gp.Parameter(
        m,
        "time",
        domain=[i, j],
        records=data.time,
        uels_on_axes=True,
        description="hours for a batch",
    )

    # Variables. All of them are logarithms, except for the choices.
    volume = gp.Variable(m, "volume", domain=j, description="of a unit")
    batch = gp.Variable(m, "batch", domain=[i, j], description="size of a batch")
    cycle = gp.Variable(m, "cycle", domain=i, description="hours for a unit of product")
    together = gp.Variable(
        m, "together", domain=j, description="units that share a batch"
    )
    in_turns = gp.Variable(
        m, "in_turns", domain=j, description="groups of units that take turns"
    )
    tank = gp.Variable(m, "tank", domain=j, description="volume of the tank behind")
    choose_together = gp.Variable(
        m,
        "choose_together",
        type="binary",
        domain=[j, n],
        description="1 for this number of units",
    )
    choose_in_turns = gp.Variable(
        m,
        "choose_in_turns",
        type="binary",
        domain=[j, n],
        description="1 for this number of groups",
    )
    build_tank = gp.Variable(
        m,
        "build_tank",
        type="binary",
        domain=j,
        description="1 if there is a tank behind the stage",
    )
    hours = gp.Variable(
        m,
        "hours",
        type="positive",
        domain=i,
        description="hours for a unit of product, no logarithm",
    )
    unit_cost = gp.Variable(
        m, "unit_cost", type="positive", domain=j, description="of the units"
    )
    tank_cost = gp.Variable(
        m, "tank_cost", type="positive", domain=j, description="of the tank behind"
    )
    volume.lo[j] = log(data.volume[0])
    volume.up[j] = log(data.volume[1])
    tank.lo[j] = log(data.no_tank)
    tank.up[j] = log(data.tank[1])
    # These limits follow from the volume of the units and from the hours.
    batch.up[i, j] = log(data.volume[1] * data.most_units) - ln(size_factor[i, j])
    cycle.up[i] = log(data.horizon) - ln(demand[i])
    batch.lo[i, j] = ln(time[i, j]) - log(data.most_units) - cycle.up[i]

    # Equations
    set_together = gp.Equation(m, "set_together", domain=j, description="its logarithm")
    set_together[j] = together[j] == gp.Sum(n, ln(gp.Ord(n)) * choose_together[j, n])
    set_in_turns = gp.Equation(m, "set_in_turns", domain=j, description="its logarithm")
    set_in_turns[j] = in_turns[j] == gp.Sum(n, ln(gp.Ord(n)) * choose_in_turns[j, n])
    one_together = gp.Equation(m, "one_together", domain=j, description="one number")
    one_together[j] = gp.Sum(n, choose_together[j, n]) == 1
    one_in_turns = gp.Equation(m, "one_in_turns", domain=j, description="one number")
    one_in_turns[j] = gp.Sum(n, choose_in_turns[j, n]) == 1

    fit = gp.Equation(
        m, "fit", domain=[i, j], description="a batch fits in the units that share it"
    )
    fit[i, j] = volume[j] + together[j] >= ln(size_factor[i, j]) + batch[i, j]
    keep_up = gp.Equation(
        m, "keep_up", domain=[i, j], description="no stage is faster than the slowest"
    )
    keep_up[i, j] = cycle[i] + in_turns[j] + batch[i, j] >= ln(time[i, j])
    in_time = gp.Equation(m, "in_time", description="everything is made in time")
    in_time[...] = gp.Sum(i, demand[i] * hours[i]) <= data.horizon

    # A tank between two stages allows batches of different sizes.
    after = batch[i, j.lead(1)]
    larger = gp.Equation(m, "larger", domain=[i, j], description="batches in front")
    larger[i, j].where[~j.last] = (
        batch[i, j] - after <= log(data.most_change) * build_tank[j]
    )
    smaller = gp.Equation(m, "smaller", domain=[i, j], description="batches in front")
    smaller[i, j].where[~j.last] = (
        after - batch[i, j] <= log(data.most_change) * build_tank[j]
    )
    least_tank = gp.Equation(m, "least_tank", domain=j, description="if there is one")
    least_tank[j].where[~j.last] = (
        tank[j] >= log(data.no_tank) + log(data.tank[0] / data.no_tank) * build_tank[j]
    )
    slack = log(data.tank_factor / data.no_tank)
    hold_before = gp.Equation(
        m, "hold_before", domain=[i, j], description="the tank holds the batch before"
    )
    hold_before[i, j].where[~j.last] = tank[j] >= log(data.tank_factor) + batch[
        i, j
    ] - (slack + batch.up[i, j]) * (1 - build_tank[j])
    hold_after = gp.Equation(
        m, "hold_after", domain=[i, j], description="the tank holds the batch after"
    )
    hold_after[i, j].where[~j.last] = tank[j] >= log(data.tank_factor) + after - (
        slack + batch.up[i, j.lead(1)]
    ) * (1 - build_tank[j])

    linear = m.getEquations()

    # Exact curves
    unit_power = together[j] + in_turns[j] + data.unit_cost[1] * volume[j]
    tank_power = data.tank_cost[1] * tank[j]
    exact_hours = gp.Equation(m, "exact_hours", domain=i, description="from logarithm")
    exact_hours[i] = hours[i] >= gp.math.exp(cycle[i])
    exact_units = gp.Equation(m, "exact_units", domain=j, description="cost of units")
    exact_units[j] = unit_cost[j] >= data.unit_cost[0] * gp.math.exp(unit_power)
    exact_tanks = gp.Equation(m, "exact_tanks", domain=j, description="cost of tanks")
    exact_tanks[j].where[~j.last] = tank_cost[j] >= data.tank_cost[0] * gp.math.exp(
        tank_power
    )

    # Tangents. The first ones are spread evenly, and each round adds another one.
    t = gp.Set(
        m,
        "t",
        records=[f"tangent-{number}" for number in range(1, GRID + ROUNDS + 1)],
        description="tangents",
    )
    used = gp.Set(m, "used", domain=t, description="tangents so far")
    used[t] = gp.Ord(t) <= GRID
    share = (gp.Ord(t) - 1) / (GRID - 1)
    at_hours = gp.Parameter(m, "at_hours", domain=[i, t], description="tangent point")
    at_units = gp.Parameter(m, "at_units", domain=[j, t], description="tangent point")
    at_tanks = gp.Parameter(m, "at_tanks", domain=[j, t], description="tangent point")
    lowest = gp.Smax(j, ln(time[i, j]) - log(data.most_units) - batch.up[i, j])
    at_hours[i, used[t]] = lowest + share * (cycle.up[i] - lowest)
    lowest = data.unit_cost[1] * volume.lo[j]
    highest = 2 * log(data.most_units) + data.unit_cost[1] * volume.up[j]
    at_units[j, used[t]] = lowest + share * (highest - lowest)
    lowest, highest = data.tank_cost[1] * tank.lo[j], data.tank_cost[1] * tank.up[j]
    at_tanks[j, used[t]] = lowest + share * (highest - lowest)

    tangent_hours = gp.Equation(
        m, "tangent_hours", domain=[i, t], description="instead of exact_hours"
    )
    tangent_hours[i, t].where[used[t]] = hours[i] >= gp.math.exp(at_hours[i, t]) * (
        1 + cycle[i] - at_hours[i, t]
    )
    tangent_units = gp.Equation(
        m, "tangent_units", domain=[j, t], description="instead of exact_units"
    )
    tangent_units[j, t].where[used[t]] = unit_cost[j] >= data.unit_cost[
        0
    ] * gp.math.exp(at_units[j, t]) * (1 + unit_power - at_units[j, t])
    tangent_tanks = gp.Equation(
        m, "tangent_tanks", domain=[j, t], description="instead of exact_tanks"
    )
    tangent_tanks[j, t].where[used[t] & ~j.last] = tank_cost[j] >= data.tank_cost[
        0
    ] * gp.math.exp(at_tanks[j, t]) * (1 + tank_power - at_tanks[j, t])

    # Objective
    cost = gp.Sum(j, unit_cost[j]) + gp.Sum(j.where[~j.last], tank_cost[j])
    exact = gp.Model(
        m,
        "batch_plant_storage",
        equations=[*linear, exact_hours, exact_units, exact_tanks],
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=cost,
    )
    bound = gp.Model(
        m,
        "batch_plant_bound",
        equations=[*linear, tangent_hours, tangent_units, tangent_tanks],
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=cost,
    )
    return exact, bound


def solve(data: Data, exact: gp.Model, bound: gp.Model) -> tuple[float, float]:
    """Return the cost of the best plant and a proven lower bound.

    Each round lets the linear model choose the units and tanks. The exact model then
    finds the best sizes for these choices, and its solution gives new tangents.
    """
    m = exact.container
    i, j, t = m["i"], m["j"], m["t"]
    choices = [m["choose_together"], m["choose_in_turns"], m["build_tank"]]
    good = (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    for number in range(GRID + 1, GRID + ROUNDS + 1):
        options = gp.Options(relative_optimality_gap=GAP / 10)
        bound.solve(solver="CPLEX", options=options, solver_options=TOLERANCES)
        if bound.status not in good:
            raise RuntimeError(f"No bound found: {bound.status.name}")
        lower = bound.objective_estimation

        for choice in choices:
            choice.fx[choice.domain] = gp.math.Round(choice.l[choice.domain])
        exact.solve(solver="SBB", options=gp.Options(relative_optimality_gap=0))
        if exact.status not in (*good, gp.ModelStatus.OptimalLocal):
            raise RuntimeError(f"No sizes found: {exact.status.name}")
        if lower > exact.objective_value * (1 + GAP / 10):
            raise RuntimeError("The bound is above the cost, so a tangent is wrong")
        if exact.objective_value - lower <= GAP * lower:
            return exact.objective_value, lower

        for choice in choices:
            choice.lo[choice.domain] = 0
            choice.up[choice.domain] = 1
        new = gp.Ord(t) == number
        m["used"][t].where[new] = True
        m["at_hours"][i, t].where[new] = m["cycle"].l[i]
        m["at_units"][j, t].where[new] = (
            m["together"].l[j]
            + m["in_turns"].l[j]
            + data.unit_cost[1] * m["volume"].l[j]
        )
        m["at_tanks"][j, t].where[new] = data.tank_cost[1] * m["tank"].l[j]
    raise RuntimeError(f"No proof after {ROUNDS} rounds")


def main() -> None:
    data = load()
    exact, bound = build_models(data)
    cost, lower = solve(data, exact, bound)

    print(f"Cost: {cost:,.2f}")
    print(f"Lower bound: {lower:,.2f}")
    m = exact.container
    names = ("in_turns", "together", "volume", "tank")
    values = {name: m[name].toDict() for name in names}
    built = m["build_tank"].toDict()
    for stage in data.time.columns:
        groups, units, volume, tank = (exp(values[name][stage]) for name in names)
        text = f"{stage}: {groups:.0f} x {units:.0f} units with {volume:,.0f} each"
        if stage != data.time.columns[-1] and built[stage] > 0.5:
            text += f", then a tank with {tank:,.0f}"
        print(text)


if __name__ == "__main__":
    main()
