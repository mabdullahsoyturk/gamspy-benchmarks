"""Trigeneration: design heat exchangers together with units for power and cooling.

A steam cycle burns fuel and makes power. Its waste heat can warm streams of the
factory, make cold in a chiller, or make more power in an organic cycle.
"""

import sys

import gamspy as gp
import pandas as pd

from minlplib.trigeneration.data_loader import Data, load

HOURS = 8760  # in a year


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    hot, cold, units = data.hot, data.cold, data.units

    # Sets
    # A hot stream passes the stages, then water, then ice. A cold stream passes the
    # stages in the other direction, and then the steam. This set must be the first:
    # its labels are also in other sets, and GAMS keeps the order of first use.
    stages = [f"stage_{k}" for k in range(1, data.stages + 1)]
    s = gp.Set(m, "s", records=["steam", *stages, "water", "ice"])
    h = gp.Set(
        m,
        "h",
        records=[*hot.index, "condenser", "steam"],
        description="hot sides: streams, condenser of the organic cycle, and steam",
    )
    c = gp.Set(
        m,
        "c",
        records=[*cold.index, "chiller", "organic", "water", "ice"],
        description="cold sides: streams, chiller, organic cycle, water, and cold "
        "from the chiller",
    )
    i = gp.Set(m, "i", domain=h, records=hot.index, description="hot streams")
    j = gp.Set(m, "j", domain=c, records=cold.index, description="cold streams")
    match = gp.Set(
        m,
        "match",
        domain=[s, h, c],
        records=[
            *[(k, x, y) for k in stages for x in hot.index for y in cold.index],
            *[(k, x, y) for k in stages for x in hot.index for y in units.index[:2]],
            *[(k, "condenser", y) for k in stages for y in cold.index],
            *[("steam", "steam", y) for y in cold.index],
            *[(k, x, k) for k in ("water", "ice") for x in hot.index],
        ],
        description="possible heat exchangers",
    )
    t = gp.Set(m, "t", records=data.days.index, description="months")
    f = gp.Set(m, "f", records=data.fuels.index, description="fuels")

    # Parameters
    def of(domain: gp.Set, name: str, records) -> gp.Parameter:
        return gp.Parameter(m, name, domain=domain, records=records.dropna())

    hot_film = of(h, "hot_film", _join(hot["film"], units["film"], h))
    cold_film = of(c, "cold_film", _join(cold["film"], units["film"], c))
    hot_flow, hot_start, hot_end = (
        of(h, f"hot_{name}", hot[name]) for name in ("flow", "start", "end")
    )
    cold_flow, cold_start, cold_end = (
        of(c, f"cold_{name}", cold[name]) for name in ("flow", "start", "end")
    )
    warm_h, cool_h, warm_c, cool_c = (
        of(side, name, _join(None, units[column], side))
        for side, name, column in (
            (h, "warm_h", "warm_end"),
            (h, "cool_h", "cool_end"),
            (c, "warm_c", "warm_end"),
            (c, "cool_c", "cool_end"),
        )
    )
    most_heat = gp.Parameter(m, "most_heat", domain=[h, c])
    hot_heat = hot_flow[h] * (hot_start[h] - hot_end[h])
    cold_heat = cold_flow[c] * (cold_end[c] - cold_start[c])
    most_heat[h, c] = gp.math.Min(
        hot_heat + 1e6 * (hot_heat == 0), cold_heat + 1e6 * (cold_heat == 0)
    )
    slack = gp.Parameter(
        m,
        "slack",
        domain=[s, h, c],
        description="turns off the limits on the gaps if there is no exchanger",
    )
    slack[match] = 300
    seconds = gp.Parameter(m, "seconds", domain=t, records=data.days * 24 * 3600)
    sun = gp.Parameter(m, "sun", domain=t, records=data.sun)
    fuel_cost = of(f, "fuel_cost", data.fuels["cost"])
    emissions = of(f, "emissions", data.fuels["emissions"])
    limit = gp.Parameter(
        m,
        "limit",
        domain=[f, t],
        records=[
            (fuel, month, kg * data.fuels.loc[fuel, "heating_value"])
            for fuel, amounts in data.available.items()
            for month, kg in amounts.items()
        ],
        description="heat of a biofuel in a month, in kJ",
    )

    # Variables: heat exchangers. All heat is in kW.
    build = gp.Variable(m, "build", type="binary", domain=[s, h, c])
    heat = gp.Variable(m, "heat", type="positive", domain=[s, h, c])
    warm_gap = gp.Variable(
        m,
        "warm_gap",
        domain=[s, h, c],
        description="degrees between both sides at the warm end of an exchanger",
    )
    cool_gap = gp.Variable(m, "cool_gap", domain=[s, h, c])
    for gap in (warm_gap, cool_gap):
        gap.lo[match] = data.least_difference
        gap.up[match] = 300
        gap.l[match] = 50
    hot_temperature = gp.Variable(
        m, "hot_temperature", domain=[s, h], description="before each step"
    )
    cold_temperature = gp.Variable(
        m, "cold_temperature", domain=[s, c], description="after each step"
    )
    hot_temperature.lo[s, i] = hot_end[i]
    hot_temperature.up[s, i] = hot_start[i]
    cold_temperature.lo[s, j] = cold_start[j]
    cold_temperature.up[s, j] = cold_end[j]

    # Variables: energy
    fuel = gp.Variable(m, "fuel", type="positive", domain=[f, t])
    solar = gp.Variable(m, "solar", type="positive", domain=t)
    area = gp.Variable(m, "area", type="positive", description="of the collector")
    area.up[...] = 1e6
    use_solar = gp.Variable(m, "use_solar", type="binary")
    steam_power, organic_power, input_heat = (
        gp.Variable(m, name, type="positive")
        for name in ("steam_power", "organic_power", "input_heat")
    )
    steam_to_chiller, steam_to_organic, steam_wasted, organic_wasted = (
        gp.Variable(m, name, type="positive")
        for name in (
            "steam_to_chiller",
            "steam_to_organic",
            "steam_wasted",
            "organic_wasted",
        )
    )

    # Equations: heat exchangers
    cool_hot = gp.Equation(m, "cool_hot", domain=[s, h])
    next_hot = hot_temperature[s.lead(1), h] + hot_end[h].where[s.last]
    cool_hot[s, i[h]] = hot_flow[h] * (hot_temperature[s, h] - next_hot) == gp.Sum(
        match[s, h, c], heat[s, h, c]
    )
    warm_cold = gp.Equation(m, "warm_cold", domain=[s, c])
    before_cold = cold_temperature[s.lead(1), c] + cold_start[c].where[s.last]
    warm_cold[s, j[c]] = cold_flow[c] * (
        cold_temperature[s, c] - before_cold
    ) == gp.Sum(match[s, h, c], heat[s, h, c])
    hot_temperature.fx["steam", i] = hot_start[i]
    cold_temperature.fx["steam", j] = cold_end[j]
    need_exchanger = gp.Equation(m, "need_exchanger", domain=[s, h, c])
    need_exchanger[match[s, h, c]] = heat[s, h, c] <= most_heat[h, c] * build[s, h, c]
    warm_end = gp.Equation(m, "warm_end", domain=[s, h, c])
    warm_end[match[s, h, c]] = warm_gap[s, h, c] <= (
        hot_temperature[s, h].where[i[h]]
        + warm_h[h]
        - cold_temperature[s, c].where[j[c]]
        - warm_c[c]
        + slack[s, h, c] * (1 - build[s, h, c])
    )
    cool_end = gp.Equation(m, "cool_end", domain=[s, h, c])
    cool_end[match[s, h, c]] = cool_gap[s, h, c] <= (
        next_hot.where[i[h]]
        + cool_h[h]
        - before_cold.where[j[c]]
        - cool_c[c]
        + slack[s, h, c] * (1 - build[s, h, c])
    )

    # Equations: energy
    supply = gp.Equation(m, "supply", domain=t, description="the same in all months")
    supply[t] = input_heat == gp.Sum(f, fuel[f, t]) + solar[t]
    enough_fuel = gp.Equation(m, "enough_fuel", domain=[f, t])
    enough_fuel[f, t].where[limit[f, t] > 0] = fuel[f, t] <= limit[f, t] / seconds[t]
    enough_sun = gp.Equation(m, "enough_sun", domain=t)
    enough_sun[t] = solar[t] <= sun[t] * area / seconds[t]
    need_solar = gp.Equation(m, "need_solar")
    need_solar[...] = area <= area.up * use_solar

    def total(side: str) -> gp.Expression:
        """Return the heat that all exchangers move to or from a unit."""
        pair = (h, side) if side in c.toList() else (side, c)
        return gp.Sum(match[s, *pair], heat[s, *pair])

    steam_cycle = gp.Equation(m, "steam_cycle")
    steam_cycle[...] = steam_power == data.steam_efficiency * input_heat
    steam_balance = gp.Equation(m, "steam_balance")
    steam_balance[...] = input_heat - steam_power == (
        total("steam") + steam_to_chiller + steam_to_organic + steam_wasted
    )
    chiller = gp.Equation(m, "chiller")
    chiller[...] = total("ice") == data.chiller_efficiency * (
        total("chiller") + steam_to_chiller
    )
    organic_cycle = gp.Equation(m, "organic_cycle")
    organic_input = total("organic") + steam_to_organic
    organic_cycle[...] = organic_power == data.organic_efficiency * organic_input
    organic_balance = gp.Equation(m, "organic_balance")
    organic_balance[...] = organic_input - organic_power == (
        total("condenser") + organic_wasted
    )
    max_power = gp.Equation(m, "max_power")
    max_power[...] = steam_power + organic_power <= data.max_power

    # Objective
    power = HOURS * (data.steam_gain * steam_power + data.organic_gain * organic_power)
    coal = float(data.fuels.loc["coal", "emissions"])
    credit = data.credit * gp.Sum(
        t,
        seconds[t] * (coal * solar[t] + gp.Sum(f, (coal - emissions[f]) * fuel[f, t])),
    )
    energy = gp.Sum([f, t], fuel_cost[f] * seconds[t] * fuel[f, t])
    energy += data.solar_running * gp.Sum(t, seconds[t] * solar[t])
    energy += data.solar_fixed * use_solar + data.solar_area * area
    cooling = data.cooling_cost * (total("water") + steam_wasted + organic_wasted)
    gaps = warm_gap[s, h, c] * cool_gap[s, h, c]
    mean_gap = gp.math.rpower(
        gaps * (warm_gap[s, h, c] + cool_gap[s, h, c]) / 2, 0.33333
    )
    size = heat[s, h, c] * (1 / hot_film[h] + 1 / cold_film[c]) / mean_gap
    exchangers = gp.Sum(
        match[s, h, c],
        data.exchanger_fixed * build[s, h, c]
        + data.exchanger_factor * gp.math.rpower(size + 1e-6, data.exchanger_exponent),
    )
    return gp.Model(
        m,
        "trigeneration",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MAX,
        objective=power + credit - energy - cooling - exchangers,
    )


def _join(streams, units, side: gp.Set):
    """Take the numbers of the streams and of the units that are on this side."""
    units = units[units.index.isin(side.toList())]
    return units if streams is None else pd.concat([streams, units])


def solve(model: gp.Model, starts: int = 6) -> float:
    """Solve from random starts, because SBB can stop at a local solution."""
    m = model.container
    match, build, heat = m["match"], m["build"], m["heat"]
    s, h, c = m["s"], m["h"], m["c"]
    best, levels = float("-inf"), {}
    for _ in range(starts):
        for gap in (m["warm_gap"], m["cool_gap"]):
            gap.l[match] = gp.math.uniform(10, 150)
        build.l[match] = gp.math.uniform(0, 1)
        heat.l[match[s, h, c]] = m["most_heat"][h, c] * gp.math.uniform(0, 1)
        model.solve(solver="SBB")
        if model.status == gp.ModelStatus.Integer and model.objective_value > best:
            best = model.objective_value
            levels = {v.name: v.records for v in m.getVariables()}
    for name, records in levels.items():
        m[name].records = records
    return best


def main() -> None:
    model = build_model(load())
    profit = solve(model)
    if profit == float("-inf"):
        sys.exit("No solution found")

    print(f"Profit: {profit:,.2f} $ in a year")
    m = model.container
    for name in ("steam_power", "organic_power"):
        print(f"{name}: {m[name].toValue():,.1f} kW")
    for (step, hot, cold), heat in m["heat"].toDict().items():
        if heat > 1e-3:
            print(f"{step}: {heat:,.1f} kW from {hot} to {cold}")


if __name__ == "__main__":
    main()
