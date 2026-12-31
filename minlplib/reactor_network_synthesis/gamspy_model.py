"""Reactor network synthesis: connect stirred reactors and choose their sizes."""

import sys

import gamspy as gp
import numpy as np

from minlplib.reactor_network_synthesis.data_loader import Data, load

GAS_CONSTANT = 1.987  # calories per mole and kelvin


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.change.index, description="components")
    j = gp.Set(m, "j", records=data.change.columns, description="reactions")
    f = gp.Set(m, "f", records=data.feeds.index, description="feeds")
    r = gp.Set(m, "r", records=range(1, data.reactors + 1), description="reactors")
    q = gp.Alias(m, "q", r)

    # Parameters
    feed_flow = gp.Parameter(m, "feed_flow", domain=f, records=data.feeds["flow"])
    feed_concentration = gp.Parameter(
        m,
        "feed_concentration",
        domain=[f, i],
        records=data.feeds.drop(columns="flow"),
        uels_on_axes=True,
    )
    factor = gp.Parameter(
        m,
        "factor",
        domain=j,
        records=data.reactions["factor"],
        description="speed of the reaction if all concentrations are 1",
    )
    activation_energy = gp.Parameter(
        m,
        "activation_energy",
        domain=j,
        records=data.reactions["activation_energy"],
        description="how much heat makes the reaction faster",
    )
    change = gp.Parameter(
        m,
        "change",
        domain=[i, j],
        records=data.change,
        uels_on_axes=True,
        description="molecules made or used in the reaction",
    )
    exponent = gp.Parameter(
        m,
        "exponent",
        domain=[i, j],
        records=data.exponent,
        uels_on_axes=True,
        description="of the concentration in the speed of the reaction",
    )

    # Variables
    def flow(name: str, domain: list[gp.Set], description: str) -> gp.Variable:
        variable = gp.Variable(
            m, name, type="positive", domain=domain, description=description
        )
        variable.up[...] = data.most_flow
        return variable

    into = flow("into", [f, r], "flow from the feed to the reactor")
    between = flow("between", [q, r], "flow from the first to the second reactor")
    between.fx[r, r] = 0  # Everything in a reactor is mixed, so this has no effect.
    out = flow("out", [r], "flow from the reactor to the product")
    through = flow("through", [r], "flow through the reactor")
    volume = gp.Variable(m, "volume", type="positive", domain=r)
    volume.up[r] = data.most_volume
    concentration = gp.Variable(
        m, "concentration", type="positive", domain=[r, i], description="in the reactor"
    )
    speed = gp.Variable(
        m, "speed", type="positive", domain=[r, j], description="of the reaction"
    )

    # Equations
    split_feed = gp.Equation(m, "split_feed", domain=f, description="use all of it")
    split_feed[f] = gp.Sum(r, into[f, r]) == feed_flow[f]
    mix = gp.Equation(m, "mix", domain=r, description="flows into the reactor")
    mix[r] = through[r] == gp.Sum(f, into[f, r]) + gp.Sum(q, between[q, r])
    split = gp.Equation(m, "split", domain=r, description="flows out of the reactor")
    split[r] = through[r] == gp.Sum(q, between[r, q]) + out[r]

    react = gp.Equation(m, "react", domain=[r, i], description="amount of a component")
    react[r, i] = (
        gp.Sum(f, feed_concentration[f, i] * into[f, r])
        + gp.Sum(q, concentration[q, i] * between[q, r])
        + volume[r] * gp.Sum(j, change[i, j] * speed[r, j])
        == concentration[r, i] * through[r]
    )

    heat = 1
    if data.temperatures:
        temperature = gp.Variable(m, "temperature", domain=r, description="in kelvin")
        temperature.lo[r], temperature.up[r] = data.temperatures
        heat = gp.math.exp(-activation_energy[j] / (GAS_CONSTANT * temperature[r]))
    kinetics = gp.Equation(m, "kinetics", domain=[r, j], description="of the reaction")
    kinetics[r, j] = speed[r, j] == factor[j] * heat * gp.Product(
        gp.Domain(i).where[exponent[i, j] > 0], concentration[r, i] ** exponent[i, j]
    )
    if data.total_volume:
        all_volume = gp.Equation(m, "all_volume", description="use all of it")
        all_volume[...] = gp.Sum(r, volume[r]) == data.total_volume

    # Objective
    product = gp.Sum(r, out[r] * concentration[r, data.product]) / gp.Sum(
        f, feed_flow[f]
    )
    return gp.Model(
        m,
        "reactor_network_synthesis",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MAX,
        objective=data.product_value * product
        - data.volume_cost * gp.Sum(r, volume[r]),
    )


def solve(model: gp.Model, tries: int = 100, seed: int = 1) -> list[float]:
    """Start from random networks, end in the best solution and return all objectives.

    In a start, the reactors are in a row. Each one gets a random share of each feed.
    """
    m = model.container
    f, r, q = m["f"], m["r"], m["q"]
    into, between, out, through, volume, concentration = (
        m[name]
        for name in ("into", "between", "out", "through", "volume", "concentration")
    )
    share = gp.Parameter(m, "share", domain=[f, r], description="of the feed")
    liters = gp.Parameter(m, "liters", domain=r, description="volume at the start")
    random = np.random.default_rng(seed)

    objectives, best = [], None
    for _ in range(tries):
        share.setRecords(random.dirichlet([3] * len(r), len(f)))
        liters.setRecords(random.uniform(1, 40, len(r)))
        into.l[f, r] = m["feed_flow"][f] * share[f, r]
        through.l[r] = gp.Sum([f, q], into.l[f, q].where[gp.Ord(q) <= gp.Ord(r)])
        between.l[q, r] = 0
        between.l[q, r].where[gp.Ord(r) == gp.Ord(q) + 1] = through.l[q]
        out.l[r] = 0
        out.l[r].where[r.last] = through.l[r]
        volume.l[r] = liters[r]
        concentration.l[r, ...] = 0.25
        if "temperature" in m:
            m["temperature"].l[r] = 500
        model.solve()
        solved = model.status == gp.ModelStatus.OptimalLocal
        objectives.append(model.objective_value if solved else float("-inf"))
        if solved and objectives[-1] == max(objectives):
            best = {
                name: variable.records.copy()
                for name, variable in m.data.items()
                if isinstance(variable, gp.Variable)
            }
    if best:
        # Solve once more from the best solution, so that the model ends there.
        for name, records in best.items():
            m[name].setRecords(records)
        model.solve()
    return objectives


def main() -> None:
    model = build_model(load(sys.argv[1] if len(sys.argv) > 1 else "ex8_3_9"))
    solve(model)

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Objective: {model.objective_value:.6f}")
    m = model.container
    for reactor, volume in m["volume"].toDict().items():
        if volume > 1e-3:
            print(f"Reactor {reactor}: volume {volume:.3f}")
    for name in ("into", "between", "out"):
        for ends, flow in m[name].toDict().items():
            if flow > 1e-3:
                print(f"{name} {ends}: {flow:.3f}")


if __name__ == "__main__":
    main()
