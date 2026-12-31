"""Launch vehicle design: the cheapest three-stage rocket that reaches its speed."""

import sys

import gamspy as gp

from minlplib.launch_vehicle_design.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    s = gp.Set(m, "s", records=data.engines.index, description="stages")
    above = gp.Alias(m, "above", s)
    k = gp.Set(m, "k", records=[1, 2, 3], description="terms of the engine costs")

    # Parameters
    engines = gp.Parameter(
        m, "engines", domain=s, records=data.engines, description="number of engines"
    )
    airframe_share = gp.Parameter(
        m,
        "airframe_share",
        domain=s,
        records=data.airframe_share,
        description="part of the inert weight that is the airframe",
    )

    def cost_terms(name: str, column: str) -> gp.Parameter:
        table = getattr(data, name)
        return gp.Parameter(
            m,
            f"{name}_{column}",
            domain=[s, k],
            records=table[["stage", "term", column]],
            description=f"{column} of term k in the cost of {name.replace('_', ' ')}",
        )

    research_factor = cost_terms("engine_research", "factor")
    research_exponent = cost_terms("engine_research", "exponent")
    production_factor = cost_terms("engine_production", "factor")
    production_exponent = cost_terms("engine_production", "exponent")

    # Variables
    def stage_variable(name: str, description: str) -> gp.Variable:
        variable = gp.Variable(m, name, domain=s, description=description)
        for stage, (lower, upper) in data.limits[name].items():
            variable.lo[stage], variable.up[stage] = lower, upper
        return variable

    inert = stage_variable("inert", "weight of the stage without propellant")
    propellant = stage_variable("propellant", "weight of the propellant")
    engine_thrust = stage_variable("engine_thrust", "thrust of one engine")
    burn_time = stage_variable("burn_time", "seconds until the stage is empty")
    speed_gain = stage_variable("speed_gain", "speed that the stage adds")
    propellant_ratio = stage_variable(
        "propellant_ratio", "propellant for each pound of inert weight"
    )
    thrust_ratio = stage_variable(
        "thrust_ratio", "thrust for each pound of weight at ignition"
    )
    mass_fraction = stage_variable(
        "mass_fraction", "part of the weight left when the stage is empty"
    )
    impulse = stage_variable(
        "impulse", "seconds that a pound of propellant gives a pound of thrust"
    )
    length = stage_variable("length", "length of the stage")
    instruments = gp.Variable(
        m, "instruments", description="weight of the instrument unit"
    )
    instruments.lo[...], instruments.up[...] = data.instrument_limits

    # The solver starts from a rocket whose stages become smaller to the top.
    inert.l[s] = 200 / gp.math.power(3, gp.Ord(s) - 1)
    propellant.l[s] = 2000 / gp.math.power(4, gp.Ord(s) - 1)
    engine_thrust.l[s] = 700 / gp.math.power(3, gp.Ord(s) - 1)
    burn_time.l[s] = 200
    for ratio in (propellant_ratio, thrust_ratio, mass_fraction, impulse, length):
        ratio.l[s] = (ratio.lo[s] + ratio.up[s]) / 2

    # Equations
    # A stage carries itself and everything above it.
    weight = (
        gp.Sum(
            above.where[gp.Ord(above) >= gp.Ord(s)], inert[above] + propellant[above]
        )
        + instruments
        + data.payload
    )
    thrust = engines[s] * engine_thrust[s]

    filling = gp.Equation(m, "filling", domain=s, description="propellant ratio")
    filling[s] = propellant[s] == propellant_ratio[s] * inert[s]

    lift = gp.Equation(m, "lift", domain=s, description="thrust ratio")
    lift[s] = thrust == thrust_ratio[s] * weight

    burning = gp.Equation(m, "burning", domain=s, description="mass fraction")
    burning[s] = propellant[s] == (1 - mass_fraction[s]) * weight

    impulse_balance = gp.Equation(
        m, "impulse_balance", domain=s, description="thrust times burn time"
    )
    impulse_balance[s] = thrust * burn_time[s] == impulse[s] * propellant[s]

    rocket_equation = gp.Equation(
        m, "rocket_equation", domain=s, description="speed that stage s adds"
    )
    rocket_equation[s] = speed_gain[s] == -data.gravity * impulse[s] * gp.math.log(
        mass_fraction[s]
    )

    lower_speed, upper_speed = data.speed_limits
    min_speed = gp.Equation(m, "min_speed", description="the rocket is fast enough")
    min_speed[...] = gp.Sum(s, speed_gain[s]) >= lower_speed
    max_speed = gp.Equation(m, "max_speed", description="the rocket isn't too fast")
    max_speed[...] = gp.Sum(s, speed_gain[s]) <= upper_speed

    # Objective, in the order of the README
    airframe = airframe_share[s] * inert[s]
    airframe_research = 5272.77 * gp.Sum(
        s,
        airframe**1.2781
        * inert[s] ** -0.1959
        * mass_fraction[s] ** 2.4242
        * thrust**0.38745
        * propellant[s] ** -0.9904,
    )
    airframe_production = (
        0.185214
        * data.launches**0.9
        * gp.Sum(
            s,
            airframe**0.3322
            * mass_fraction[s] ** -1.5935
            * propellant[s] ** 0.2362
            * length[s] ** 0.1079
            * engines[s] ** 0.1616,
        )
    )
    millions = engine_thrust[s] / 1000
    engine_research = gp.Sum(
        [s, k], research_factor[s, k] * millions ** research_exponent[s, k]
    )
    engine_production = gp.Sum(
        s,
        (engines[s] * data.launches) ** 0.93
        * gp.Sum(k, production_factor[s, k] * millions ** production_exponent[s, k]),
    )
    instrument_unit = 0.015822 * (instruments * 1000) ** 0.786
    instrument_cost = (
        10.35 * (instrument_unit - 35.5) + data.launches**0.9 * instrument_unit
    )
    operations = 8.5 * data.launches * (3 * gp.Sum(s, propellant[s]) / 1000) ** 0.46

    return gp.Model(
        m,
        "launch_vehicle_design",
        equations=m.getEquations(),
        problem="NLP",
        sense="min",
        objective=airframe_research
        + airframe_production
        + engine_research
        + engine_production
        + instrument_cost
        + operations,
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found: {model.status.name}")

    print(f"Total cost: {model.objective_value:,.2f}")
    for name in ("propellant", "inert", "engine_thrust", "burn_time", "speed_gain"):
        values = model.container[name].toDict().values()
        print(f"{name}: {', '.join(f'{value:,.1f}' for value in values)}")


if __name__ == "__main__":
    main()
