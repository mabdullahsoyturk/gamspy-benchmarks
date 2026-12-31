"""Water network design: choose pipes that bring water to all places at least cost."""

import sys
from collections.abc import Callable
from math import pi

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.water_network_design.data_loader import (
    City,
    Network,
    load_city,
    load_network,
)

STEPS = {"water": 30, "shamir": 20, "hanoi": 10}
# Head loss depends so much on the diameter that a size can't be almost chosen.
EXACT = {"solver": "SBB", "solver_options": {"epint": 1e-9}}


def build_city_model(data: City, start: pd.DataFrame | None = None) -> gp.Model:
    """Build the model with pumps, where a pipe can have any diameter."""
    m = gp.Container()
    pipes = data.pipes

    # Sets
    n = gp.Set(m, "n", records=data.demand.index, description="places")
    h = gp.Alias(m, "h", n)
    r = gp.Set(
        m, "r", domain=n, records=data.reservoirs.index, description="reservoirs"
    )
    p = gp.Set(m, "p", records=pipes.index, description="pipes")
    ends = gp.Set(
        m,
        "ends",
        domain=[p, n, h],
        records=pipes[["from", "to"]].reset_index(),
        description="a pipe goes from n to h",
    )

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=n, records=data.demand, description="of a place"
    )
    least_head = gp.Parameter(
        m, "least_head", domain=n, records=data.least_head, description="limit"
    )
    supply, water_cost, pump_cost = (
        gp.Parameter(m, name, domain=n, records=data.reservoirs[name])
        for name in ("supply", "water_cost", "pump_cost")
    )
    length = gp.Parameter(
        m, "length", domain=p, records=pipes["length"], description="of a pipe"
    )

    # Variables
    flow = gp.Variable(
        m, "flow", domain=p, description="negative if it goes the other way"
    )
    diameter = gp.Variable(m, "diameter", domain=p, description="of a pipe")
    head = gp.Variable(m, "head", domain=n, description="height plus pressure")
    pumped = gp.Variable(
        m, "pumped", type="positive", domain=n, description="water from a reservoir"
    )
    if start is not None:
        flow.setRecords(start["flow"])
        flow.lo[p] = gp.SpecialValues.NEGINF
        flow.up[p] = gp.SpecialValues.POSINF
        diameter.setRecords(start["diameter"])
    else:
        diameter.l[p] = sum(data.diameter) / 2
    diameter.lo[p] = data.diameter[0]
    diameter.up[p] = data.diameter[1]
    head.lo[n] = least_head[n]
    pumped.up[n] = supply[n]

    # Equations
    balance = gp.Equation(
        m, "balance", domain=n, description="what arrives leaves or is used"
    )
    balance[n] = (
        gp.Sum(ends[p, h, n], flow[p]) + pumped[n].where[r[n]]
        == gp.Sum(ends[p, n, h], flow[p]) + demand[n]
    )
    friction = gp.Equation(
        m, "friction", domain=p, description="water loses pressure in a pipe"
    )
    friction[p] = gp.Sum(ends[p, n, h], head[n] - head[h]) == (
        data.friction
        * length[p]
        * gp.math.sign_power(flow[p], 2)
        / diameter[p] ** data.diameter_exponent
    )

    # Objective
    water = gp.Sum(r[n], water_cost[n] * pumped[n])
    pumping = gp.Sum(r[n], pump_cost[n] * pumped[n] * (head[n] - least_head[n]))
    building = data.pipe_cost * gp.Sum(p, length[p] * diameter[p] ** data.cost_exponent)
    return gp.Model(
        m,
        "city_water",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=(water + pumping) / data.interest + building,
    )


def build_network_model(data: Network, start: pd.DataFrame | None = None) -> gp.Model:
    """Build the model without pumps, where only some diameters can be bought."""
    m = gp.Container()
    nodes, pipes, diameters = data.nodes, data.pipes, data.diameters
    total = nodes["demand"].sum()

    # Sets
    n = gp.Set(m, "n", records=nodes.index, description="places, the source first")
    h = gp.Alias(m, "h", n)
    p = gp.Set(m, "p", records=pipes.index, description="pipes")
    k = gp.Set(m, "k", records=diameters.index, description="sizes of pipes")
    ends = gp.Set(
        m,
        "ends",
        domain=[p, n, h],
        records=pipes[["from", "to"]].reset_index(),
        description="a pipe goes from n to h",
    )

    # Parameters
    demand = gp.Parameter(
        m, "demand", domain=n, records=nodes["demand"], description="of a place"
    )
    least_head = nodes["height"] + nodes["least_pressure"]
    most_head = nodes["height"] + nodes["most_pressure"]
    lowest = gp.Parameter(
        m, "lowest", domain=n, records=least_head, description="least head"
    )
    highest = gp.Parameter(
        m,
        "highest",
        domain=n,
        records=most_head,
        description="most head",
    )
    length = gp.Parameter(
        m, "length", domain=p, records=pipes["length"], description="of a pipe"
    )
    roughness = gp.Parameter(
        m, "roughness", domain=p, records=pipes["roughness"], description="of a pipe"
    )
    most_speed = gp.Parameter(
        m, "most_speed", domain=p, records=pipes["most_speed"], description="of water"
    )
    diameter = gp.Parameter(
        m, "diameter", domain=k, records=diameters["diameter"], description="of a size"
    )
    cost = gp.Parameter(
        m, "cost", domain=k, records=diameters["cost"], description="of a meter"
    )

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[p, k],
        description="1 if the pipe has this size",
    )
    flow = gp.Variable(
        m, "flow", domain=p, description="negative if it goes the other way"
    )
    head = gp.Variable(m, "head", domain=n, description="height plus pressure")
    if start is not None:
        flow.setRecords(start["flow"])
    flow.lo[p] = -total
    flow.up[p] = total
    head.lo[n] = lowest[n]
    head.up[n] = highest[n]
    head.l[n] = (lowest[n] + highest[n]) / 2
    choose.l[p, k] = 1 / len(diameters)

    # Equations
    one_size = gp.Equation(m, "one_size", domain=p, description="a pipe has one size")
    one_size[p] = gp.Sum(k, choose[p, k]) == 1
    balance = gp.Equation(
        m, "balance", domain=n, description="what arrives leaves or is used"
    )
    balance[n].where[gp.Ord(n) > 1] = (
        gp.Sum(ends[p, h, n], flow[p]) == gp.Sum(ends[p, n, h], flow[p]) + demand[n]
    )
    friction = gp.Equation(
        m, "friction", domain=p, description="water loses pressure in a pipe"
    )
    friction[p] = gp.Sum(ends[p, n, h], head[n] - head[h]) == (
        10.7
        * length[p]
        * gp.math.sign_power(flow[p] / roughness[p], 1.852)
        * gp.Sum(k, choose[p, k] / diameter[k] ** 4.87)
    )
    capacity = most_speed[p] * gp.Sum(k, pi / 4 * diameter[k] ** 2 * choose[p, k])
    forward = gp.Equation(m, "forward", domain=p, description="water isn't too fast")
    forward[p] = flow[p] <= capacity
    backward = gp.Equation(m, "backward", domain=p, description="the other way")
    backward[p] = -flow[p] <= capacity

    return gp.Model(
        m,
        "water_network",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=gp.Sum([p, k], cost[k] * length[p] * choose[p, k]),
    )


def change(model: gp.Model, total: float, random: np.random.Generator) -> pd.DataFrame:
    """Change a solution at random, less if a pipe can have any diameter."""
    m = model.container
    start = pd.DataFrame({"flow": pd.Series(m["flow"].toDict())})
    if isinstance(m["diameter"], gp.Variable):
        start["flow"] += random.normal(0, 0.05 * total, len(start))
        factor = np.exp(random.normal(0, 0.15, len(start)))
        start["diameter"] = pd.Series(m["diameter"].toDict()) * factor
    else:
        start["flow"] += random.normal(0, 0.2 * total, len(start))
    return start


def search(
    build: Callable[..., gp.Model],
    data: City | Network,
    steps: int,
    target: float = 0,
) -> gp.Model:
    """Solve the model again and again, each time from a change of the best solution.

    Stop early if the cost isn't higher than the target.
    """
    random = np.random.default_rng(0)
    demand = data.demand if isinstance(data, City) else data.nodes["demand"]
    best = None
    for _ in range(steps):
        start = None if best is None else change(best, demand.sum(), random)
        model = build(data, start)
        if isinstance(data, City):
            model.solve()
        else:
            model.solve(**EXACT)
        solved = model.status in (
            gp.ModelStatus.Integer,
            gp.ModelStatus.OptimalLocal,
            gp.ModelStatus.OptimalGlobal,
        )
        if solved and (best is None or model.objective_value < best.objective_value):
            best = model
        if best is None:
            sys.exit("No solution found")
        if best.objective_value <= target:
            break
    return best


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "water"
    if name == "water":
        data, build = load_city(), build_city_model
    else:
        data, build = load_network(name), build_network_model
    model = search(build, data, STEPS[name])
    print(f"Cost: {model.objective_value:,.3f}")

    m = model.container
    if name == "water":
        diameter = m["diameter"].toDict()
        for place, amount in m["pumped"].toDict().items():
            if amount > 0:
                print(f"Reservoir {place}: {amount:.3f} cubic meters per second")
    else:
        choose = m["choose"].toDict()
        sizes = data.diameters["diameter"]
        diameter = {
            pipe: sizes[int(size)]
            for (pipe, size), chosen in choose.items()
            if chosen > 0.5
        }
    flow = m["flow"].toDict()
    for pipe, row in data.pipes.iterrows():
        print(
            f"{row['from']} to {row['to']}: diameter {diameter[pipe]:.3f} m, "
            f"flow {flow[pipe]:.3f}"
        )


if __name__ == "__main__":
    main()
