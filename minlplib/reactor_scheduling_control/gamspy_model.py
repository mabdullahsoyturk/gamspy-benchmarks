"""Reactor scheduling and control: choose the order of the products and the changes.

One reactor makes all products in a cycle. Between two products, the flow through the
reactor changes until the concentration fits the next product. For five products there
are only 24 orders, so we solve the model for each of them.
"""

import itertools
import sys

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.reactor_scheduling_control.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    """Build the model. The set `follows` has the order of the products."""
    m = gp.Container()
    products = data.products

    # Sets
    i = gp.Set(m, "i", records=products.index, description="products")
    j = gp.Alias(m, "j", i)
    follows = gp.Set(
        m, "follows", domain=[i, j], description="product j is made right after i"
    )
    e = gp.Set(
        m, "e", records=range(1, data.elements + 1), description="parts of a change"
    )
    p = gp.Set(
        m, "p", records=range(1, len(data.points) + 1), description="points in a part"
    )
    r = gp.Alias(m, "r", p)
    last_part, last_point = str(data.elements), str(len(data.points))

    # Parameters
    def of_product(name: str, description: str) -> gp.Parameter:
        records = products[name]
        return gp.Parameter(m, name, domain=i, records=records, description=description)

    demand = of_product("demand", "in kg in an hour")
    price = of_product("price", "in $/kg")
    storage_cost = of_product("storage_cost", "of a kg for an hour")
    flow = of_product("flow", "while the product is made, in l/h")
    concentration = of_product("concentration", "while it is made, in mol/l")
    rate = gp.Parameter(m, "rate", domain=i, description="kg made in an hour")
    rate[i] = flow[i] * (data.feed - concentration[i])
    weight = gp.Parameter(m, "weight", domain=[r, p], records=np.array(data.weights))
    point = gp.Parameter(m, "point", domain=p, records=np.array(data.points))

    # Variables: the cycle
    cycle = gp.Variable(m, "cycle", type="positive", description="length in hours")
    cycle.lo[...] = 1
    cycle.up[...] = data.max_cycle
    duration = gp.Variable(
        m, "duration", type="positive", domain=i, description="of making a product"
    )
    change_time = gp.Variable(
        m, "change_time", type="positive", domain=i, description="after a product"
    )
    change_time.lo[i] = data.min_change

    # Variables: the changes
    q = gp.Variable(m, "q", type="positive", domain=[i, e, p], description="flow")
    q.up[i, e, p] = data.max_flow
    c = gp.Variable(
        m, "c", type="positive", domain=[i, e, p], description="concentration"
    )
    slope = gp.Variable(
        m, "slope", domain=[i, e, p], description="change of the concentration in 1 h"
    )

    # Equations: the cycle
    enough_time = gp.Equation(m, "enough_time")
    enough_time[...] = gp.Sum(i, duration[i] + change_time[i]) <= cycle
    enough = gp.Equation(m, "enough", domain=i, description="amount of each product")
    enough[i] = rate[i] * duration[i] >= demand[i] * cycle

    # Equations: the changes
    next_flow = gp.Sum(follows[i, j], flow[j])
    next_concentration = gp.Sum(follows[i, j], concentration[j])
    reaction = gp.Equation(
        m, "reaction", domain=[i, e, p], description="balance of the reactor"
    )
    reaction[i, e, p] = slope[i, e, p] == q[i, e, p] * (
        data.feed - c[i, e, p]
    ) / data.volume - data.reaction_rate * gp.math.power(c[i, e, p], 3)
    move = gp.Equation(
        m, "move", domain=[i, e, p], description="concentration at each point"
    )
    before = concentration[i].where[e.first] + c[i, e.lag(1), last_point]
    part = change_time[i] / data.elements
    move[i, e, p] = c[i, e, p] == before + part * gp.Sum(
        r, weight[r, p] * slope[i, e, r]
    )
    first_flow = gp.Equation(m, "first_flow", domain=i)
    first_flow[i] = q[i, "1", "1"] == flow[i]
    last_flow = gp.Equation(m, "last_flow", domain=i)
    last_flow[i] = q[i, last_part, last_point] == next_flow
    last_concentration = gp.Equation(m, "last_concentration", domain=i)
    last_concentration[i] = c[i, last_part, last_point] == next_concentration

    # Objective
    time = part * (e.ord - 1 + point[p])
    distance = gp.math.sqr(c[i, e, p] - next_concentration) + gp.math.sqr(
        q[i, e, p] - next_flow
    )
    changes = gp.Sum([i, e, p], weight[p, last_point] * time * distance) / data.elements
    income = gp.Sum(i, price[i] * rate[i] * duration[i])
    storage = gp.Sum(
        i, storage_cost[i] * rate[i] * (1 - duration[i] / cycle) * duration[i] / 2
    )
    return gp.Model(
        m,
        "reactor_scheduling_control",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MAX,
        objective=(income - data.change_cost * changes) / cycle - storage,
    )


def solve_order(model: gp.Model, order: str) -> float:
    """Solve the model for one order, and return the profit."""
    m = model.container
    i, e, p = m["i"], m["e"], m["p"]
    m["follows"].setRecords(itertools.pairwise(order + order[0]))
    # From a larger flow, some orders end in a solution with a large loss.
    m["cycle"].l[...] = 100
    m["duration"].l[i] = 10
    m["change_time"].l[i] = 10
    m["q"].l[i, e, p] = 10
    m["c"].l[i, e, p] = 0.3
    m["slope"].l[i, e, p] = 0
    model.solve(solver="CONOPT")
    if model.status != gp.ModelStatus.OptimalLocal:
        return -np.inf
    return model.objective_value


def solve(data: Data) -> tuple[gp.Model, pd.Series]:
    """Return the model with the best order, and the profit of each order."""
    model = build_model(data)
    first, *others = data.products.index  # a cycle can start with any product
    orders = ["".join([first, *rest]) for rest in itertools.permutations(others)]
    profits = pd.Series({order: solve_order(model, order) for order in orders})
    solve_order(model, profits.idxmax())
    return model, profits


def main() -> None:
    model, profits = solve(load())

    if model.status != gp.ModelStatus.OptimalLocal:
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Profit: {model.objective_value:,.2f} $ in an hour")
    m = model.container
    print(f"Cycle: {m['cycle'].toValue():.2f} hours")
    duration, change_time = m["duration"].toDict(), m["change_time"].toDict()
    for i in profits.idxmax():
        print(f"{i}: {duration[i]:.2f} hours, then {change_time[i]:.2f} to change")


if __name__ == "__main__":
    main()
