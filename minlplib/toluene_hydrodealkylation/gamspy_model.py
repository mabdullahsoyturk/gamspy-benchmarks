"""Hydrodealkylation of toluene: choose the units of a plant and how to run them."""

import math
import sys

import gamspy as gp
import numpy as np
import pandas as pd
from gamspy.exceptions import GamspyException

from minlplib.toluene_hydrodealkylation import data_loader as constants
from minlplib.toluene_hydrodealkylation.data_loader import MINUTES, Data, load

EXPONENT = (constants.HEAT_RATIO - 1) / constants.HEAT_RATIO
SMALL = 1e-4  # avoids a division by zero in units that aren't used
STARTS = 5

# Kinds of units in which all streams have the same pressure or temperature
SAME_PRESSURE = ["mixer", "splitter", "switch", "flash", "absorber"]
SAME_TEMPERATURE = ["splitter", "switch", "flash", "membrane", "pump"]


def find_choice(units: pd.DataFrame, stream: str) -> str | None:
    """Go back from a stream to the outlet of a switch that decides if it is used."""
    for _, unit in units.iterrows():
        if stream in unit["outlets"]:
            if unit["kind"] == "switch":
                return stream
            if len(unit["inlets"]) == 1:
                return find_choice(units, unit["inlets"][0])
    return None


def build_model(data: Data, start: pd.Series | None = None) -> gp.Model:
    """Build the model. The start has a first guess of each temperature."""
    m = gp.Container()
    units, components = data.units, data.components
    order = list(components.index)  # from light to heavy

    # Sets
    s = gp.Set(m, "s", records=data.streams, description="streams")
    r = gp.Alias(m, "r", s)
    c = gp.Set(m, "c", records=order, description="components")
    k = gp.Alias(m, "k", c)
    u = gp.Set(m, "u", records=units.index, description="units")

    def of_kind(kind: str) -> gp.Set:
        names = units.index[units["kind"] == kind]
        return gp.Set(m, kind, domain=u, records=names, description="kind of unit")

    def connect(name: str, pairs: list[tuple[str, str]], text: str) -> gp.Set:
        return gp.Set(m, name, domain=[u, s], records=pairs, description=text)

    inlets = [
        (name, stream) for name, row in units.iterrows() for stream in row["inlets"]
    ]
    outlets = [
        (name, stream) for name, row in units.iterrows() for stream in row["outlets"]
    ]
    inlet = connect("inlet", inlets, "stream enters the unit")
    outlet = connect("outlet", outlets, "stream leaves the unit")
    # A flash, column, membrane or absorber has two outlets. The first one is the gas of
    # a flash or absorber, the top of a column, or what passes through a membrane.
    upper = connect(
        "upper",
        [(name, row["outlets"][0]) for name, row in units.iterrows()],
        "first outlet",
    )
    lower = connect(
        "lower",
        [(name, row["outlets"][-1]) for name, row in units.iterrows()],
        "last outlet",
    )

    # Parameters
    def of_component(name: str) -> gp.Parameter:
        return gp.Parameter(m, name, domain=c, records=components[name])

    def of_unit(name: str, records: pd.Series | dict, text: str) -> gp.Parameter:
        return gp.Parameter(
            m, name, domain=u, records=pd.Series(records), description=text
        )

    heat_capacity = gp.Parameter(
        m,
        "heat_capacity",
        domain=s,
        records=data.compositions @ components["heat_capacity"],
        description="kJ per kmol and kelvin",
    )

    # Variables of the streams
    def positive(name: str, domain: list, text: str) -> gp.Variable:
        return gp.Variable(m, name, type="positive", domain=domain, description=text)

    flow = positive("flow", [s, c], "amount of the component in the stream")
    total = positive("total", [s], "amount of the stream")
    temperature = positive("temperature", [s], "temperature of the stream")
    pressure = positive("pressure", [s], "pressure of the stream")
    choose = gp.Variable(
        m, "choose", type="binary", domain=s, description="1 if a switch sends it here"
    )
    flow.up[s, c] = 30
    total.up[s] = 50
    temperature.lo[s] = 3
    temperature.up[s] = 10
    pressure.lo[s] = 0.1
    pressure.up[s] = 4
    for stream, (coldest, hottest) in data.temperatures.items():
        temperature.lo[stream] = coldest
        temperature.up[stream] = hottest
    if start is not None:
        guess = gp.Parameter(m, "guess", domain=s, records=start)
        temperature.l[s] = gp.math.Max(
            temperature.lo[s], gp.math.Min(guess[s], temperature.up[s])
        )
    for stream, value in data.pressures.items():
        pressure.fx[stream] = value

    # Variables of the units
    size = positive("size", [u], "size, which decides the cost of the unit")
    unit_pressure = positive("unit_pressure", [u], "pressure in the unit")
    unit_temperature = positive("unit_temperature", [u], "temperature in the unit")

    # What enters and leaves a unit. Many units have only one inlet or one outlet.
    flow_in = gp.Sum(inlet[u, s], flow[s, c])
    flow_out = gp.Sum(outlet[u, s], flow[s, c])
    flow_up = gp.Sum(upper[u, s], flow[s, c])
    flow_down = gp.Sum(lower[u, s], flow[s, c])
    total_in = gp.Sum(inlet[u, s], total[s])
    total_up = gp.Sum(upper[u, s], total[s])
    total_down = gp.Sum(lower[u, s], total[s])
    temperature_in = gp.Sum(inlet[u, s], temperature[s])
    temperature_out = gp.Sum(outlet[u, s], temperature[s])
    pressure_in = gp.Sum(inlet[u, s], pressure[s])
    pressure_out = gp.Sum(outlet[u, s], pressure[s])
    heat = heat_capacity[s] * total[s] * temperature[s]  # in 100 kJ per minute
    heat_in = gp.Sum(inlet[u, s], heat)
    heat_out = gp.Sum(outlet[u, s], heat)

    def equation(name: str, domain: list, text: str) -> gp.Equation:
        return gp.Equation(m, name, domain=domain, description=text)

    # ---------------------------------------------------------------- Streams and units
    add_up = equation("add_up", [s], "amount of a stream")
    add_up[s] = total[s] == gp.Sum(c, flow[s, c])

    reactor, splitter = of_kind("reactor"), of_kind("splitter")
    balance = equation("balance", [u, c], "what enters a unit also leaves")
    balance[u, c].where[~reactor[u] & ~splitter[u]] = flow_in == flow_out

    def is_at_unit_pressure(name: str, stream: str) -> bool:
        kind, is_outlet = units.at[name, "kind"], (name, stream) in outlets
        return (
            kind in SAME_PRESSURE
            or (kind == "column" and is_outlet)
            or (kind == "membrane" and stream != units.at[name, "outlets"][0])
        )

    gas, solvent = units.at["absorber", "inlets"]
    ends = inlets + outlets
    at_pressure = connect(
        "at_pressure",
        [end for end in ends if is_at_unit_pressure(*end)],
        "stream has the pressure of the unit",
    )
    at_temperature = connect(
        "at_temperature",
        [
            (name, stream)
            for name, stream in ends
            if units.at[name, "kind"] in SAME_TEMPERATURE
            or (name == "absorber" and stream != gas)
        ],
        "stream has the temperature of the unit",
    )
    same_pressure = equation("same_pressure", [u, s], "pressure in the unit")
    same_pressure[at_pressure[u, s]] = pressure[s] == unit_pressure[u]
    same_temperature = equation("same_temperature", [u, s], "temperature in the unit")
    same_temperature[at_temperature[u, s]] = temperature[s] == unit_temperature[u]

    # ------------------------------------------------------------------------- Feeds
    for name, stream in (("hydrogen", "1"), ("toluene", "66"), ("solvent", solvent)):
        column = "hydrogen_feed" if name == "hydrogen" else "toluene_feed"
        content = gp.Parameter(
            m, f"{name}_content", domain=c, records=components[column]
        )
        feed = equation(f"feed_{name}", [c], "content of a feed")
        feed[c] = flow[stream, c] == content[c] * total[stream]

    # -------------------------------------------- Switches, junctions and splitters
    # A switch sends everything to one outlet. Its branches meet again in a junction,
    # which takes the temperature and the pressure of the branch that is used.
    switch, junction = of_kind("switch"), of_kind("junction")
    choose_one = equation("choose_one", [u], "a switch has one open outlet")
    choose_one[switch[u]] = gp.Sum(outlet[u, s], choose[s]) == 1
    only_chosen = equation("only_chosen", [u, s], "nothing leaves the other one")
    only_chosen[u, s].where[switch[u] & outlet[u, s]] = total[s] <= 50 * choose[s]

    decides = gp.Set(
        m,
        "decides",
        domain=[r, s],
        records=[
            (find_choice(units, stream), stream)
            for name, stream in inlets
            if units.at[name, "kind"] == "junction"
        ],
        description="inlet s of a junction is used if outlet r of a switch is open",
    )
    closed = gp.Sum(decides[r, s], 1 - choose[r])
    for name, state, most in (
        ("temperature", temperature, 7),
        ("pressure", pressure, 4),
    ):
        at_most = equation(f"{name}_at_most", [u, s], f"{name} after a junction")
        at_most[u, s].where[junction[u] & inlet[u, s]] = (
            gp.Sum(outlet[u, r], state[r]) <= state[s] + most * closed
        )
        at_least = equation(f"{name}_at_least", [u, s], f"{name} after a junction")
        at_least[u, s].where[junction[u] & inlet[u, s]] = (
            gp.Sum(outlet[u, r], state[r]) >= state[s] - most * closed
        )

    # A splitter can use both outlets, which get the composition of the inlet.
    share = positive("share", [s], "part of the inlet that goes to this outlet")
    share.up["20"] = 0.5
    split = equation("split", [u, s, c], "content of an outlet")
    split[u, s, c].where[splitter[u] & outlet[u, s]] = flow[s, c] == share[s] * gp.Sum(
        inlet[u, r], flow[r, c]
    )
    split_all = equation("split_all", [u], "a splitter divides everything")
    split_all[splitter[u]] = gp.Sum(outlet[u, s], share[s]) == 1

    # ------------------------------------------------------------------------ Mixers
    mixer = of_kind("mixer")
    mix = equation("mix", [u], "the heat of the inlets adds up")
    mix[mixer[u]].where[~u.sameAs("quench-mixer")] = heat_in == heat_out
    # The hot gas from the reactor evaporates a cold liquid, which takes heat.
    quench = equation("quench", [], "the hot gas loses the heat of evaporation")
    quench[...] = heat_capacity["15"] * (
        total["15"] * temperature["15"] - total["16"] * temperature["16"]
    ) == constants.EVAPORATION_HEAT / 100 * (
        flow["20", "benzene"] + flow["20", "toluene"]
    )

    # ----------------------------------- Heaters and coolers (size: 1e12 kJ per year)
    heater, cooler = of_kind("heater"), of_kind("cooler")
    warm = equation("warm", [u], "heat that a heater adds")
    warm[heater[u]] = size[u] == 1e-10 * MINUTES * (heat_out - heat_in)
    cool = equation("cool", [u], "heat that a cooler removes")
    cool[cooler[u]] = size[u] == 1e-10 * MINUTES * (heat_in - heat_out)
    drop = of_unit("drop", data.pressure_drop, "loss of pressure")
    lose_pressure = equation("lose_pressure", [u], "pressure after the unit")
    lose_pressure[u].where[heater[u] | cooler[u] | reactor[u]] = (
        pressure_out == pressure_in - drop[u]
    )
    # The gas from the reactor heats the gas that goes there.
    exchange = equation("exchange", [], "both sides exchange the same heat")
    exchange[...] = size["exchanger-cold"] == size["exchanger-hot"]
    hot_in, hot_out, cold_in, cold_out = (
        temperature[units.at[side, end][0]]
        for side in ("exchanger-hot", "exchanger-cold")
        for end in ("inlets", "outlets")
    )
    hot_end = equation("hot_end", [], "25 kelvins between the streams")
    hot_end[...] = hot_in >= cold_out + 0.25
    cold_end = equation("cold_end", [], "25 kelvins between the streams")
    cold_end[...] = hot_out >= cold_in + 0.25

    # ------------------------------ Pumps, valves and compressors (size: power in kW)
    pump, valve, compressor = of_kind("pump"), of_kind("valve"), of_kind("compressor")
    raise_pressure = equation("raise_pressure", [u], "pressure after a pump")
    raise_pressure[pump[u]] = pressure_out >= pressure_in
    lower_pressure = equation("lower_pressure", [u], "pressure after a valve")
    lower_pressure[valve[u]] = pressure_out <= pressure_in
    expand = equation("expand", [u], "a gas gets colder in a valve")
    expand[valve[u]] = (
        temperature_out * pressure_in**EXPONENT
        == temperature_in * pressure_out**EXPONENT
    )
    ratio = positive("ratio", [u], "temperature after a compressor divided by before")
    ratio.lo[u] = 1
    ratio.up[u] = 8 / 3
    size.up[compressor] = 100
    compress = equation("compress", [u], "pressure after a compressor")
    compress[compressor[u]] = pressure_out == pressure_in * ratio[u] ** (1 / EXPONENT)
    get_hot = equation("get_hot", [u], "a gas gets hotter in a compressor")
    get_hot[compressor[u]] = temperature_out == ratio[u] * temperature_in
    use_power = equation("use_power", [u], "power of a compressor")
    use_power[compressor[u]] = size[u] == constants.COMPRESSOR_FACTOR / (
        constants.COMPRESSOR_EFFICIENCY * EXPONENT
    ) * (ratio[u] - 1) * gp.Sum(inlet[u, s], 100 * temperature[s] * total[s] / 60)

    # ------------------------------------------ Reactors (size: volume in cubic meters)
    average = positive("average", [u], "average temperature in a reactor")
    conversion = positive("conversion", [u], "part of the toluene that reacts")
    selectivity = positive("selectivity", [u], "part of it that ends as benzene")
    reacted = positive("reacted", [u], "amount of toluene that reacts")
    size.up[reactor] = 200
    average.lo[u] = 8.9427
    average.up[u] = 9.776
    conversion.up[u] = 0.973
    toluene_in = gp.Sum(inlet[u, s], flow[s, "toluene"])
    mean = equation("mean", [u], "average temperature")
    mean[reactor[u]] = average[u] == (temperature_in + temperature_out) / 2
    convert = equation("convert", [u], "a large and hot reactor converts more")
    convert[reactor[u]] = (1 - conversion[u]) * gp.math.sqr(
        1
        + constants.CONVERSION_FACTOR
        * constants.SPEED
        * gp.math.exp(-constants.ACTIVATION / (100 * average[u]))
        * size[u]
        * gp.math.sqrt(toluene_in / 60 + SMALL)
        * (total_in / 60 + SMALL) ** (-1.5)
    ) == 1
    select = equation("select", [u], "a high conversion makes more diphenyl")
    select[reactor[u]] = (
        1 - selectivity[u]
        == constants.DIPHENYL_FACTOR
        * (1 - conversion[u]) ** constants.DIPHENYL_EXPONENT
    )
    use_toluene = equation("use_toluene", [u], "toluene that reacts")
    use_toluene[reactor[u]] = reacted[u] == conversion[u] * toluene_in
    reaction, side_reaction = of_component("reaction"), of_component("side_reaction")
    react = equation("react", [u, c], "what leaves a reactor")
    react[reactor[u], c] = flow_out == flow_in + reacted[u] * (
        reaction[c] + side_reaction[c] * (1 - selectivity[u]) / 2
    )
    enough_hydrogen = equation("enough_hydrogen", [u], "hydrogen in a reactor")
    enough_hydrogen[reactor[u]] = gp.Sum(inlet[u, s], flow[s, "H2"]) >= 5 * gp.Sum(
        inlet[u, s], flow[s, "benzene"] + flow[s, "toluene"] + flow[s, "diphenyl"]
    )
    # The reaction sets heat free, which heats the gas or is removed with water.
    get_hotter = equation("get_hotter", [], "the adiabatic reactor isn't cooled")
    get_hotter[...] = constants.REACTION_HEAT / 100 * reacted["adiabatic-reactor"] == (
        heat_capacity["11"] * total["11"] * temperature["11"]
        - heat_capacity["10"] * total["10"] * temperature["10"]
    )
    stay_same = equation("stay_same", [], "the isothermal reactor is cooled")
    stay_same[...] = temperature["13"] == temperature["12"]
    reaction_heat = (
        1e-12 * constants.REACTION_HEAT * MINUTES * reacted["isothermal-reactor"]
    )

    # --------------------------------------------- Vapor pressure (Antoine) and flashes
    antoine_a, antoine_b, antoine_c = (of_component(f"antoine_{n}") for n in "abc")

    def log_vapor_pressure(t, c):
        """Return the logarithm of the vapor pressure at the temperature t."""
        return (
            antoine_a[c] - antoine_b[c] / (100 * t + antoine_c[c]) - math.log(7500.6168)
        )

    def key_set(name: str, table: pd.DataFrame, column: str) -> gp.Set:
        return gp.Set(m, name, domain=[u, c], records=list(table[column].items()))

    flash = of_kind("flash")
    flash_key = key_set("flash_key", data.flashes, "key")
    vapor = positive("vapor", [u, c], "part of the component that becomes gas")
    for table, bound in ((data.least_vapor, vapor.lo), (data.most_vapor, vapor.up)):
        for (name, component), value in table.stack().items():
            bound[name, component] = value
    for name, row in data.flashes.iterrows():
        unit_temperature.lo[name] = row["coldest"]
        unit_temperature.up[name] = row["hottest"]
        unit_pressure.lo[name] = row["least_pressure"]
        unit_pressure.up[name] = row["most_pressure"]
    unit_vapor_pressure = gp.math.exp(log_vapor_pressure(unit_temperature[u], c))
    key_vapor_pressure = gp.math.exp(log_vapor_pressure(unit_temperature[u], k))
    evaporate = equation("evaporate", [u, c], "gas from a flash")
    evaporate[flash[u], c] = flow_up == vapor[u, c] * flow_in
    boil = equation("boil", [u], "the liquid boils (Raoult)")
    boil[flash[u]] = unit_pressure[u] * total_down == gp.Sum(
        c, unit_vapor_pressure * flow_down
    )
    relate = equation("relate", [u, c], "gas compared with the key component")
    relate[flash[u], c].where[~flash_key[u, c]] = vapor[u, c] * gp.Sum(
        flash_key[u, k], (1 - vapor[u, k]) * key_vapor_pressure
    ) == (1 - vapor[u, c]) * unit_vapor_pressure * gp.Sum(flash_key[u, k], vapor[u, k])

    # -------------------------------------------- Distillation columns (size: trays)
    column = of_kind("column")
    light_key = key_set("light_key", data.columns, "light_key")
    heavy_key = key_set("heavy_key", data.columns, "heavy_key")
    lighter = gp.Set(
        m,
        "lighter",
        domain=[u, c],
        records=[
            (name, component)
            for name, key in data.columns["light_key"].items()
            for component in order[: order.index(key)]
        ],
        description="components that all leave at the top",
    )
    heavier = gp.Set(
        m,
        "heavier",
        domain=[u, c],
        records=[
            (name, component)
            for name, key in data.columns["heavy_key"].items()
            for component in order[order.index(key) + 1 :]
        ],
        description="components that all leave at the bottom",
    )
    # The volatility is the vapor pressure of the light key divided by the other one's.
    log_volatility = positive("log_volatility", [u], "its logarithm, on average")
    reflux = positive("reflux", [u], "least reflux ratio")
    stages = positive("stages", [u], "least number of stages")
    for name, row in data.columns.iterrows():
        unit_pressure.lo[name] = row["least_pressure"]
        unit_pressure.up[name] = row["most_pressure"]
        stages.lo[name] = row["least_stages"]
        stages.up[name] = row["most_stages"]
        reflux.lo[name] = row["least_reflux"]
        reflux.up[name] = row["most_reflux"]
    all_light = equation("all_light", [u, c], "light components")
    all_light[lighter[u, c]] = flow_down == 0
    all_heavy = equation("all_heavy", [u, c], "heavy components")
    all_heavy[heavier[u, c]] = flow_up == 0
    little_heavy = equation("little_heavy", [u, c], "5 % of the heavy key at the top")
    little_heavy[heavy_key[u, c]] = flow_up <= 0.05 * flow_in
    push_in = equation("push_in", [u], "the feed has at least the column's pressure")
    push_in[column[u]] = pressure_in >= unit_pressure[u]
    boil_bottom = equation("boil_bottom", [u], "the heavy key boils at the bottom")
    boil_bottom[column[u]] = gp.math.log(unit_pressure[u]) == gp.Sum(
        [lower[u, s], heavy_key[u, c]], log_vapor_pressure(temperature[s], c)
    )
    boil_top = equation("boil_top", [u], "the light key boils at the top")
    boil_top[column[u]].where[~u.sameAs("stabilizer-column")] = gp.math.log(
        unit_pressure[u]
    ) == gp.Sum([upper[u, s], light_key[u, c]], log_vapor_pressure(temperature[s], c))
    average_volatility = equation("average_volatility", [u], "mean of top and bottom")
    average_volatility[column[u]] = 2 * log_volatility[u] == gp.Sum(
        [outlet[u, s], light_key[u, c]], log_vapor_pressure(temperature[s], c)
    ) - gp.Sum([outlet[u, s], heavy_key[u, c]], log_vapor_pressure(temperature[s], c))
    underwood = equation("underwood", [u], "least reflux ratio (Underwood)")
    underwood[column[u]] = (
        reflux[u]
        * (gp.math.exp(log_volatility[u]) - 1)
        * gp.Sum(light_key[u, c], flow_in)
        == total_in
    )
    fenske = equation("fenske", [u], "least number of stages (Fenske)")
    fenske[column[u]] = stages[u] * log_volatility[u] == gp.math.log(
        (total_up + SMALL) / (gp.Sum(heavy_key[u, c], flow_up) + SMALL)
    ) + gp.math.log((total_down + SMALL) / (gp.Sum(light_key[u, c], flow_down) + SMALL))
    count_trays = equation("count_trays", [u], "twice the least number of ideal ones")
    count_trays[column[u]] = size[u] == 2 * stages[u] / constants.COLUMN_EFFICIENCY

    # --------------------------------- Membranes (size: amount that enters per minute)
    membrane = of_kind("membrane")
    permeability = of_component("permeability")
    area = positive("area", [u], "area of a membrane in square meters")
    area.lo[u] = 100
    area.up[u] = 10000
    part = (flow[s, c] + SMALL) / (total[s] + SMALL)
    # From cm3 through a cm2 in a second for a cm of mercury to our units
    factor = 1e4 / 22400 / 1000 * 60 * 750.062
    pass_membrane = equation("pass_membrane", [u, c], "higher pressure pushes more")
    pass_membrane[membrane[u], c] = flow_up == factor * permeability[c] * area[u] * (
        unit_pressure[u] * (gp.Sum(inlet[u, s], part) + gp.Sum(lower[u, s], part)) / 2
        - gp.Sum(upper[u, s], pressure[s] * part)
    )
    behind = equation("behind", [u], "lower pressure behind a membrane")
    behind[membrane[u]] = gp.Sum(upper[u, s], pressure[s]) <= unit_pressure[u]
    hydrogen_up = gp.Sum(upper[u, s], flow[s, "H2"])
    recover = equation("recover", [u], "half of the hydrogen passes")
    recover[membrane[u]] = hydrogen_up >= 0.5 * gp.Sum(inlet[u, s], flow[s, "H2"])
    purify = equation("purify", [u], "half of what passes is hydrogen")
    purify[membrane[u]] = hydrogen_up >= 0.5 * total_up
    measure = equation("measure", [u], "size of a membrane")
    measure[membrane[u]] = size[u] == total_in

    # ------------------------------------------------------- Absorber (size: trays)
    # Toluene washes the benzene out of a gas (Kremser).
    washed = units.at["absorber", "outlets"][0]
    size.up["absorber"] = 40
    working = (
        constants.ABSORBER_EFFICIENCY * size["absorber"]
    )  # trays that would do the same if they were ideal
    use_absorber = gp.Variable(
        m, "use_absorber", type="binary", description="1 if used"
    )
    only_used = equation("only_used", [], "nothing enters an absorber that isn't used")
    only_used[...] = total[gas] + total[solvent] <= 25 * use_absorber

    def series(factor: float, terms):
        """Return 1 + factor + factor^2 + ... for a number of terms."""
        return (factor**terms - 1) / (factor - 1)

    dose = equation("dose", [], "solvent for an absorption factor of 1.4")
    dose[...] = total[solvent] * pressure[solvent] == 1.4 * total[gas] * gp.math.exp(
        log_vapor_pressure(data.temperatures[solvent][0], "benzene")
    )
    wash_benzene = equation("wash_benzene", [], "benzene that stays in the gas")
    wash_benzene[...] = (
        flow[washed, "benzene"] * series(1.4, working + 1) == flow[gas, "benzene"]
    )
    wash_toluene = equation("wash_toluene", [], "toluene that ends up in the gas")
    wash_toluene[...] = flow[washed, "toluene"] * series(4, working + 1) == flow[
        gas, "toluene"
    ] + flow[solvent, "toluene"] * series(4, working + SMALL)
    kept = of_component("kept")
    keep = equation("keep", [c], "other components mostly stay")
    keep[c].where[kept[c] > 0] = flow[washed, c] * kept[c] == flow[gas, c]

    # ----------------------------------------------------------------- Requirements
    total.fx["31"] = data.benzene
    pure_benzene = equation("pure_benzene", [], "purity of the benzene")
    pure_benzene[...] = flow["31", "benzene"] >= 0.9997 * total["31"]
    rich_recycle = equation("rich_recycle", [], "hydrogen in the gas that is reused")
    rich_recycle[...] = flow["72", "H2"] >= 0.5 * total["72"]

    # -------------------------------------------------------------------- Objective
    price = gp.Parameter(m, "price", domain=s, records=pd.Series(data.prices))
    fuel = gp.Set(m, "fuel", domain=s, records=data.fuel, description="gas to burn")
    fuel_price = of_component("fuel_price")
    fixed_cost = of_unit("fixed_cost", units["fixed_cost"], "cost if the unit is used")
    size_cost = of_unit("size_cost", units["size_cost"], "cost for the size")
    needs = connect(
        "needs",
        [
            (name, find_choice(units, row["inlets"][0]))
            for name, row in units.iterrows()
            if row["fixed_cost"] > 0 and find_choice(units, row["inlets"][0])
        ],
        "unit is used if this outlet of a switch is open",
    )
    trade = gp.Sum(s, price[s] * total[s]) + gp.Sum(
        [fuel[s], c], fuel_price[c] * flow[s, c]
    )
    profit = (
        MINUTES / 1000 * trade
        - gp.Sum(needs[u, s], fixed_cost[u] * choose[s])
        - (fixed_cost["absorber"] + fixed_cost["absorber-compressor"]) * use_absorber
        - gp.Sum(u, size_cost[u] * size[u])
        - constants.ELECTRICITY * gp.Sum(compressor[u], size[u])
        - constants.COOLING * reaction_heat
        - constants.OTHER_COST
    )
    return gp.Model(
        m,
        "toluene_hydrodealkylation",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MAX,
        objective=profit,
    )


def choose_starts(data: Data, count: int) -> list[pd.Series]:
    """Choose random temperatures for the streams, always the same ones."""
    random = np.random.default_rng(0)
    return [
        pd.Series(random.uniform(3, 5, len(data.streams)), index=data.streams)
        for _ in range(count)
    ]


def solve_from(data: Data, start: pd.Series) -> gp.Model | None:
    """Solve the model from one start. Return None if no solution was found."""
    model = build_model(data, start)
    try:
        model.solve()
    except GamspyException:  # the solver can fail from a bad start
        return None
    # The solver for this type of model finds local optima.
    solved = model.status in (
        gp.ModelStatus.Integer,
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.OptimalGlobal,
    )
    return model if solved else None


def solve(data: Data, starts: list[pd.Series]) -> gp.Model:
    """Solve the model from each start and return it with the best solution."""
    best = None
    for start in starts:
        model = solve_from(data, start)
        if model and (best is None or model.objective_value > best.objective_value):
            best = model
    if best is None:
        sys.exit("No solution found")
    return best


def main() -> None:
    data = load()
    model = solve(data, choose_starts(data, STARTS))

    print(f"Profit per year: {1000 * model.objective_value:,.0f} dollars")
    m = model.container
    total, temperature, pressure = (
        m[name].toDict() for name in ("total", "temperature", "pressure")
    )
    size = m["size"].toDict()
    for name, unit in data.units.iterrows():
        if unit["size_cost"] and size[name] > 1e-3 and total[unit["inlets"][0]] > 1e-3:
            print(f"{name}: size {size[name]:.4g}")
    print(
        pd.DataFrame(
            {"total": total, "temperature": temperature, "pressure": pressure}
        )[lambda table: table["total"] > 1e-3].round(3)
    )


if __name__ == "__main__":
    main()
