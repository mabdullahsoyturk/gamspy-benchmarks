"""Heat exchanger network synthesis: reuse the heat of hot streams for cold ones."""

import sys

import gamspy as gp
import pandas as pd

from minlplib.heat_exchanger_network.data_loader import Data, load


def mean_difference(first, second):
    """Return an approximation of the logarithmic mean of two temperature differences.

    It is from Chen. Unlike the logarithmic mean, it is defined if both are equal.
    """
    return (first * second * (first + second) / 2) ** (1 / 3)


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    hot, cold, steam, water = data.hot, data.cold, data.steam, data.water

    # Sets
    i = gp.Set(m, "i", records=hot.index, description="hot streams")
    j = gp.Set(m, "j", records=cold.index, description="cold streams")
    k = gp.Set(
        m,
        "k",
        records=range(1, data.stages + 2),
        description="borders of the stages, from the hot end to the cold end",
    )
    stage = gp.Set(
        m,
        "stage",
        domain=k,
        records=range(1, data.stages + 1),
        description="stages, named after their hot border",
    )
    first, last = "1", str(data.stages + 1)

    # Parameters
    def stream(name: str, domain: gp.Set, records: pd.Series, text: str):
        return gp.Parameter(m, name, domain=domain, records=records, description=text)

    hot_supply = stream("hot_supply", i, hot["supply"], "first temperature")
    hot_target = stream("hot_target", i, hot["target"], "last temperature")
    hot_capacity = stream("hot_capacity", i, hot["capacity"], "heat for a kelvin")
    hot_transfer = stream("hot_transfer", i, hot["transfer"], "heat transfer")
    cold_supply = stream("cold_supply", j, cold["supply"], "first temperature")
    cold_target = stream("cold_target", j, cold["target"], "last temperature")
    cold_capacity = stream("cold_capacity", j, cold["capacity"], "heat for a kelvin")
    cold_transfer = stream("cold_transfer", j, cold["transfer"], "heat transfer")
    surplus = hot_capacity[i] * (hot_supply[i] - hot_target[i])
    need = cold_capacity[j] * (cold_target[j] - cold_supply[j])

    # Variables
    def positive(name: str, domain: list[gp.Set], text: str) -> gp.Variable:
        return gp.Variable(m, name, type="positive", domain=domain, description=text)

    def binary(name: str, domain: list[gp.Set], text: str) -> gp.Variable:
        return gp.Variable(m, name, type="binary", domain=domain, description=text)

    exchange = binary("exchange", [i, j, k], "1 if the streams meet in stage k")
    cooler = binary("cooler", [i], "1 if the hot stream needs cooling water")
    heater = binary("heater", [j], "1 if the cold stream needs steam")
    heat = positive("heat", [i, j, k], "heat exchanged in stage k")
    cooling = positive("cooling", [i], "heat that goes to the cooling water")
    heating = positive("heating", [j], "heat that comes from the steam")
    hot_at = positive("hot_at", [i, k], "temperature of the hot stream at border k")
    cold_at = positive("cold_at", [j, k], "temperature of the cold stream there")
    gap = positive("gap", [i, j, k], "difference of the temperatures there")
    cooler_gap = positive("cooler_gap", [i], "difference at the hot end of a cooler")
    heater_gap = positive("heater_gap", [j], "difference at the cold end of a heater")

    hot_at.lo[i, k] = hot_target[i]
    hot_at.up[i, k] = hot_supply[i]
    cold_at.lo[j, k] = cold_supply[j]
    cold_at.up[j, k] = cold_target[j]
    hot_at.fx[i, first] = hot_supply[i]
    cold_at.fx[j, last] = cold_supply[j]
    for difference in (gap, cooler_gap, heater_gap):
        difference.lo[...] = data.least_difference

    # Start
    gap.l[i, j, k] = gp.math.Max(data.least_difference, hot_supply[i] - cold_supply[j])
    cooler_gap.l[i] = hot_supply[i] - water["target"]
    heater_gap.l[j] = steam["target"] - cold_supply[j]

    # Equations
    def equation(name: str, domain: list[gp.Set], text: str) -> gp.Equation:
        return gp.Equation(m, name, domain=domain, description=text)

    cool_stage = equation("cool_stage", [i, k], "hot streams lose heat")
    cool_stage[i, stage[k]] = hot_capacity[i] * (
        hot_at[i, k] - hot_at[i, k.lead(1)]
    ) == gp.Sum(j, heat[i, j, k])
    heat_stage = equation("heat_stage", [j, k], "cold streams gain heat")
    heat_stage[j, stage[k]] = cold_capacity[j] * (
        cold_at[j, k] - cold_at[j, k.lead(1)]
    ) == gp.Sum(i, heat[i, j, k])
    cool_rest = equation("cool_rest", [i], "water does the rest")
    cool_rest[i] = hot_capacity[i] * (hot_at[i, last] - hot_target[i]) == cooling[i]
    heat_rest = equation("heat_rest", [j], "steam does the rest")
    heat_rest[j] = cold_capacity[j] * (cold_target[j] - cold_at[j, first]) == heating[j]

    only_exchangers = equation("only_exchangers", [i, j, k], "no heat without a unit")
    only_exchangers[i, j, stage[k]] = (
        heat[i, j, k] <= gp.math.Min(surplus, need) * exchange[i, j, k]
    )
    only_coolers = equation("only_coolers", [i], "no cooling without a unit")
    only_coolers[i] = cooling[i] <= surplus * cooler[i]
    only_heaters = equation("only_heaters", [j], "no heating without a unit")
    only_heaters[j] = heating[j] <= need * heater[j]

    # The differences only matter if there is an exchanger.
    slack = gp.math.Max(0, cold_target[j] - hot_target[i] + data.least_difference)
    hot_end = equation("hot_end", [i, j, k], "difference at the hot end")
    hot_end[i, j, stage[k]] = gap[i, j, k] <= hot_at[i, k] - cold_at[j, k] + slack * (
        1 - exchange[i, j, k]
    )
    cold_end = equation("cold_end", [i, j, k], "difference at the cold end")
    cold_end[i, j, stage[k]] = gap[i, j, k.lead(1)] <= hot_at[i, k.lead(1)] - cold_at[
        j, k.lead(1)
    ] + slack * (1 - exchange[i, j, k])
    cooler_end = equation("cooler_end", [i], "difference at the hot end of a cooler")
    cooler_end[i] = cooler_gap[i] <= hot_at[i, last] - water["target"]
    heater_end = equation("heater_end", [j], "difference at the cold end of a heater")
    heater_end[j] = heater_gap[j] <= steam["target"] - cold_at[j, first]

    # Objective
    units = (
        gp.Sum([i, j, stage[k]], exchange[i, j, k])
        + gp.Sum(i, cooler[i])
        + gp.Sum(j, heater[j])
    )
    area = (
        gp.Sum(
            [i, j, stage[k]],
            heat[i, j, k]
            * (1 / hot_transfer[i] + 1 / cold_transfer[j])
            / mean_difference(gap[i, j, k], gap[i, j, k.lead(1)]),
        )
        + gp.Sum(
            i,
            cooling[i]
            * (1 / hot_transfer[i] + 1 / water["transfer"])
            / mean_difference(hot_target[i] - water["supply"], cooler_gap[i]),
        )
        + gp.Sum(
            j,
            heating[j]
            * (1 / cold_transfer[j] + 1 / steam["transfer"])
            / mean_difference(steam["supply"] - cold_target[j], heater_gap[j]),
        )
    )
    return gp.Model(
        m,
        "heat_exchanger_network",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=data.unit_cost * units
        + data.area_cost * area
        + water["cost"] * gp.Sum(i, cooling[i])
        + steam["cost"] * gp.Sum(j, heating[j]),
    )


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (
        gp.ModelStatus.Integer,
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.OptimalGlobal,
    ):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost per year: {model.objective_value:,.2f}")
    m = model.container
    for (hot, cold, stage), heat in m["heat"].toDict().items():
        if heat > 1e-3:
            print(f"Stage {stage}: {hot} gives {heat:,.1f} to {cold}")
    for name, text in (("cooling", "water cools"), ("heating", "steam heats")):
        for stream, heat in m[name].toDict().items():
            if heat > 1e-3:
                print(f"At the end: {text} {stream} with {heat:,.1f}")


if __name__ == "__main__":
    main()
