"""Hydrothermal scheduling: when to use the water of a reservoir to save fuel."""

import sys

import gamspy as gp

from minlplib.hydrothermal_scheduling.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    t = gp.Set(m, "t", records=data.demand.index, description="periods")

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=t, records=data.demand, description="demand in period t"
    )

    # Variables
    steam = gp.Variable(
        m, "steam", domain=t, description="power of the steam plant in MW"
    )
    hydro = gp.Variable(
        m,
        "hydro",
        type="positive",
        domain=t,
        description="power of the hydro plant in MW",
    )
    volume = gp.Variable(
        m,
        "volume",
        domain=t,
        description="water in the reservoir at the end of period t",
    )
    steam.lo[t] = data.steam_min
    steam.up[t] = data.steam_max
    hydro.up[t] = data.hydro_max
    volume.lo[t] = data.volume_min
    volume.up[t] = data.volume_max

    # Equations
    enough_power = gp.Equation(
        m, "enough_power", domain=t, description="power covers the demand and losses"
    )
    enough_power[t] = steam[t] + hydro[t] >= demand[t] + data.loss * gp.math.sqr(
        hydro[t]
    )

    reservoir = gp.Equation(
        m, "reservoir", domain=t, description="water in the reservoir"
    )
    before = data.first_volume * gp.Number(1).where[t.first] + volume[t - 1]
    outflow = data.water_fixed + data.water_linear * hydro[t]
    reservoir[t] = volume[t] == before + data.hours * (data.inflow - outflow)

    heat = gp.Sum(
        t,
        data.fuel_fixed
        + data.fuel_linear * steam[t]
        + data.fuel_quadratic * gp.math.sqr(steam[t]),
    )
    return gp.Model(
        m,
        "hydrothermal_scheduling",
        equations=[enough_power, reservoir],
        problem="QCP",
        sense="min",
        objective=data.fuel_price * data.hours * heat,
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    # The model is convex, so every local optimum is also a global one.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found: {model.status.name}")

    print(f"Fuel cost: {model.objective_value:.8g}")
    hydro = model.container["hydro"].toDict()
    for period, power in model.container["steam"].toDict().items():
        print(f"{period}: steam {power:.0f} MW, hydro {hydro[period]:.0f} MW")


if __name__ == "__main__":
    main()
