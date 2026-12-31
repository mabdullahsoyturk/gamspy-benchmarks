"""Feed tray location: the best place for the feed of a distillation column."""

import sys

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.feed_tray_location.data_loader import GAS_CONSTANT, Data, load


def log_vapor_pressure(t, component):
    """Return the logarithm of the vapor pressure at temperature t (Wagner)."""
    a, b, c, d = (component[f"wagner_{letter}"] for letter in "abcd")
    x = 1 - t / component["critical_temperature"]
    return component["log_critical_pressure"] + (
        component["critical_temperature"]
        / t
        * (a * x + b * x**1.5 + c * x**3 + d * x**6)
    )


def vapor_enthalpy(t, component, base: float):
    """Return the kJ that warm a kmol of vapor from the base temperature to t."""

    def integral(t):
        return sum(component[f"heat_{n}"] * t ** (n + 1) / (n + 1) for n in range(4))

    return integral(t) - integral(base)


def vaporization_heat(t, component):
    """Return the heat in kJ that turns a kmol of liquid into vapor.

    By the law of Clausius and Clapeyron, it follows from the slope of the vapor
    pressure.
    """
    a, b, c, d = (component[f"wagner_{letter}"] for letter in "abcd")
    critical = component["critical_temperature"]
    x = 1 - t / critical
    curve = a * x + b * x**1.5 + c * x**3 + d * x**6
    slope = a + 1.5 * b * x**0.5 + 3 * c * x**2 + 6 * d * x**5
    return -GAS_CONSTANT * (critical * curve + t * slope)


def spread(data: Data, values: pd.Series) -> list[float]:
    """Return a value for each stage, evenly spaced on the trays."""
    trays = np.linspace(values["lowest"], values["highest"], data.trays)
    return [values["reboiler"], *trays, values["condenser"]]


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    components = data.components.assign(
        log_critical_pressure=np.log(data.components["critical_pressure"])
    )
    stages = range(1, data.trays + 3)
    bottom, top = "1", str(data.trays + 2)
    light = components.index[0]

    # Sets
    i = gp.Set(m, "i", records=stages, description="stages from bottom to top")
    j = gp.Set(m, "j", records=components.index, description="components")
    tray = gp.Set(
        m,
        "tray",
        domain=i,
        records=stages[1:-1],
        description="stages between the reboiler and the condenser",
    )

    # Parameters
    property_of = {
        name: gp.Parameter(m, name, domain=j, records=components[name])[j]
        for name in components
    }
    pressure = gp.Parameter(
        m,
        "pressure",
        domain=i,
        records=list(zip(stages, spread(data, data.pressure), strict=True)),
        description="pressure on a stage",
    )
    guess = gp.Parameter(
        m,
        "guess",
        domain=i,
        records=list(zip(stages, spread(data, data.guess), strict=True)),
        description="first guess of the temperature",
    )
    share = property_of["feed_share"]

    # Variables
    def positive(name: str, domain: list[gp.Set], text: str) -> gp.Variable:
        return gp.Variable(m, name, type="positive", domain=domain, description=text)

    x = positive("x", [i, j], "part of the component in the liquid")
    y = positive("y", [i, j], "part of the component in the vapor")
    liquid = positive("liquid", [i], "liquid that flows down from the stage")
    vapor = positive("vapor", [i], "vapor that rises from the stage")
    temperature = positive("temperature", [i], "temperature of the stage")
    feed = positive("feed", [i], "feed that enters on the tray")
    use = gp.Variable(
        m, "use", type="binary", domain=i, description="1 if the feed enters there"
    )
    reflux = positive(
        "reflux", [], "liquid that goes back for each kmol of top product"
    )
    top_product = positive("top_product", [], "amount of the top product")
    bottom_product = positive("bottom_product", [], "amount of the bottom product")

    x.up[i, j] = 1
    y.up[i, j] = 1
    x.lo[top, light] = data.least_purity
    vapor.fx[top] = 0
    feed.up[i] = data.feed
    feed.fx[i].where[~tray[i]] = 0
    use.fx[i].where[~tray[i]] = 0
    temperature.lo[i] = data.guess.min() - 10
    temperature.up[i] = data.guess.max() + 10
    for variable, (low, high) in (
        (reflux, data.reflux),
        (top_product, data.top_product),
        (bottom_product, data.bottom_product),
    ):
        variable.lo[...] = low
        variable.up[...] = high

    # Start with a little of the feed on each tray, and more benzene at the top.
    temperature.l[i] = guess[i]
    height = (i.val - 1) / (len(stages) - 1)
    x.l[i, light] = 0.4 + 0.5 * height
    y.l[i, light] = 0.2 + 0.8 * height
    x.l[i, j].where[~j.sameAs(light)] = 1 - x.l[i, light]
    y.l[i, j].where[~j.sameAs(light)] = 1 - y.l[i, light]
    reflux.l[...] = 0.45
    top_product.l[...] = 60
    bottom_product.l[...] = 40
    vapor.l[i].where[i.val < len(stages)] = 1.45 * 60
    liquid.l[i] = 0.45 * 60 + data.feed * (1 - height)
    use.l[tray] = 1 / data.trays
    feed.l[tray] = data.feed / data.trays

    # Equations
    def equation(name: str, domain: list[gp.Set], text: str) -> gp.Equation:
        return gp.Equation(m, name, domain=domain, description=text)

    equilibrium = equation("equilibrium", [i, j], "vapor and liquid are in balance")
    equilibrium[i, j] = y[i, j] * pressure[i] == x[i, j] * gp.math.exp(
        log_vapor_pressure(temperature[i], property_of)
    )
    same_sum = equation("same_sum", [i], "the parts have the same sum")
    same_sum[i] = gp.Sum(j, y[i, j]) == gp.Sum(j, x[i, j])

    # The liquid comes from above and the vapor from below.
    balance = equation("balance", [i, j], "what enters a stage also leaves")
    balance[i, j].where[~i.sameAs(top)] = (
        liquid[i] * x[i, j] + vapor[i] * y[i, j]
        == liquid[i.lead(1)] * x[i.lead(1), j]
        + vapor[i.lag(1)] * y[i.lag(1), j]
        + share * feed[i]
    )
    total = equation("total", [i], "the same for the whole amount")
    total[i].where[~i.sameAs(top)] = (
        liquid[i] + vapor[i] == liquid[i.lead(1)] + vapor[i.lag(1)] + feed[i]
    )

    # The condenser turns all vapor into liquid. The reflux flows back.
    before = str(data.trays + 1)
    condense = equation("condense", [j], "content of the condenser")
    condense[j] = (liquid[top] + top_product) * x[top, j] == vapor[before] * y[
        before, j
    ]
    condense_all = equation("condense_all", [], "amount in the condenser")
    condense_all[...] = liquid[top] + top_product == vapor[before]
    flow_back = equation("flow_back", [], "definition of the reflux ratio")
    flow_back[...] = liquid[top] == reflux * top_product
    drain = equation("drain", [], "the reboiler's liquid is the bottom product")
    drain[...] = liquid[bottom] == bottom_product

    # Trays are neither heated nor cooled.
    base = data.guess["condenser"]
    scale = 1e4  # makes the numbers in the equation smaller
    vapor_heat = vapor_enthalpy(temperature[i], property_of, base) / scale
    hot = gp.Variable(m, "hot", domain=i, description="heat in a kmol of vapor")
    cold = gp.Variable(m, "cold", domain=i, description="heat in a kmol of liquid")
    define_hot = equation("define_hot", [i], "definition of the heat in the vapor")
    define_hot[i] = hot[i] == gp.Sum(j, y[i, j] * vapor_heat)
    define_cold = equation("define_cold", [i], "definition of the heat in the liquid")
    define_cold[i] = cold[i] == gp.Sum(
        j,
        x[i, j] * (vapor_heat - vaporization_heat(temperature[i], property_of) / scale),
    )
    cold.l[i] = -3  # about the heat that turns a kmol of vapor into liquid
    feed_heat = sum(
        row["feed_share"]
        * (
            vapor_enthalpy(data.feed_temperature, row, base)
            - vaporization_heat(data.feed_temperature, row)
        )
        for _, row in components.iterrows()
    )
    keep_heat = equation("keep_heat", [i], "the heat that enters a tray also leaves")
    keep_heat[tray[i]] = (
        liquid[i] * cold[i] + vapor[i] * hot[i]
        == liquid[i.lead(1)] * cold[i.lead(1)]
        + vapor[i.lag(1)] * hot[i.lag(1)]
        + feed_heat / scale * feed[i]
    )

    enter = equation("enter", [], "all of the feed enters")
    enter[...] = gp.Sum(tray[i], feed[i]) == data.feed
    one_tray = equation("one_tray", [], "the feed enters on one tray")
    one_tray[...] = gp.Sum(tray[i], use[i]) == 1
    only_there = equation("only_there", [i], "and on no other")
    only_there[tray[i]] = feed[i] <= data.feed * use[i]

    return gp.Model(
        m,
        "feed_tray_location",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MAX,
        objective=top_product - data.reflux_cost * reflux,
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

    m = model.container
    print(f"Objective: {model.objective_value:.4f}")
    print(f"Top product: {m['top_product'].toValue():.2f}")
    print(f"Reflux ratio: {m['reflux'].toValue():.4f}")
    light = data.components.index[0]
    columns = {name: m[name].toDict() for name in ("temperature", "liquid", "vapor")}
    columns[light] = {
        stage: part for (stage, name), part in m["x"].toDict().items() if name == light
    }
    columns["feed"] = m["feed"].toDict()
    print(pd.DataFrame(columns).round(3).sort_index(ascending=False))


if __name__ == "__main__":
    main()
