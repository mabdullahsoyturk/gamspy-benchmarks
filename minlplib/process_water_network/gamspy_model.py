"""Process water network: reuse and treat the water of a plant.

The model has many local solutions, so we solve it from many random start values.
"""

import sys

import gamspy as gp

from minlplib.process_water_network.data_loader import Data, load

FRESH, RIVER = "fresh", "river"


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    processes, units = list(data.water.index), list(data.units.index)
    pipes = [
        (start, end)
        for start in [FRESH, *processes, *units]
        for end in [*processes, *units, RIVER]
        if start != end and (start, end) != (FRESH, RIVER)
    ]

    # Sets
    n = gp.Set(
        m,
        "n",
        records=[FRESH, *processes, *units, RIVER],
        description="fresh water, processes, treatment units and the river",
    )
    to = gp.Alias(m, "to_node", n)
    p = gp.Set(m, "p", domain=n, records=processes, description="processes")
    t = gp.Set(m, "t", domain=n, records=units, description="treatment units")
    pipe = gp.Set(m, "pipe", domain=[n, to], records=pipes, description="possible")
    j = gp.Set(m, "j", records=data.dirt.columns, description="contaminants")

    # Parameters
    need = gp.Parameter(
        m, "need", domain=n, records=data.water, description="water of a process in t/h"
    )
    dirt = gp.Parameter(
        m,
        "dirt",
        domain=[n, j],
        records=1000 * data.dirt,
        uels_on_axes=True,
        description="that a process adds, in g/h",
    )
    limit = gp.Parameter(
        m,
        "limit",
        domain=[n, j],
        records=data.limit,
        uels_on_axes=True,
        description="for the water into a process, in ppm",
    )
    limit[RIVER, j] = data.river_limit
    keep = gp.Parameter(
        m,
        "keep",
        domain=[n, j],
        records=1 - data.removal,
        uels_on_axes=True,
        description="share that is left after a treatment unit",
    )
    keep[p[n], j] = 1
    investment, operating = (
        gp.Parameter(m, name, domain=n, records=data.units[name])
        for name in ("investment", "operating")
    )
    total = data.water.sum()
    max_flow = gp.Parameter(m, "max_flow", domain=[n, to])
    max_flow[pipe[n, to]] = gp.math.Min(
        need[n] + total * (need[n] == 0), need[to] + total * (need[to] == 0)
    )

    # Variables
    flow = gp.Variable(m, "flow", type="positive", domain=[n, to], description="in t/h")
    flow.up[pipe[n, to]] = max_flow[n, to]
    build = gp.Variable(
        m,
        "build",
        type="binary",
        domain=[n, to],
        description="1 if the pipe is built",
    )
    through = gp.Variable(
        m,
        "through",
        type="positive",
        domain=n,
        description="flow through a process or a treatment unit",
    )
    through.fx[p[n]] = need[n]
    through.up[t[n]] = total
    after = gp.Variable(
        m,
        "after",
        type="positive",
        domain=[n, j],
        description="ppm after a process or a treatment unit",
    )
    # The dirtiest water is right after a process.
    after.up[n, j] = (1000 * data.dirt.div(data.water, axis=0) + data.limit).max(
        axis=None
    )
    after.fx[FRESH, j] = 0

    # Equations
    arrives = gp.Sum(pipe[to, n], flow[to, n] * after[to, j])
    water_in = gp.Equation(m, "water_in", domain=n)
    water_in[n].where[p[n] | t[n]] = gp.Sum(pipe[to, n], flow[to, n]) == through[n]
    water_out = gp.Equation(m, "water_out", domain=n)
    water_out[n].where[p[n] | t[n]] = gp.Sum(pipe[n, to], flow[n, to]) == through[n]
    balance = gp.Equation(
        m, "balance", domain=[n, j], description="contaminants in g/h"
    )
    balance[n, j].where[p[n] | t[n]] = (
        through[n] * after[n, j] == keep[n, j] * arrives + dirt[n, j]
    )
    clean_enough = gp.Equation(m, "clean_enough", domain=[n, j])
    clean_enough[p[n], j] = arrives <= limit[n, j] * need[n]
    clean_river = gp.Equation(m, "clean_river", domain=j)
    clean_river[j] = (
        gp.Sum(pipe[n, RIVER], flow[n, RIVER] * (after[n, j] - limit[RIVER, j])) <= 0
    )
    removed = gp.Equation(
        m,
        "removed",
        domain=j,
        description="all contaminants are removed or go to the river",
    )
    removed[j] = gp.Sum(p, dirt[p, j]) == gp.Sum(
        t[n], (1 - keep[n, j]) * arrives
    ) + gp.Sum(pipe[n, RIVER], flow[n, RIVER] * after[n, j])
    need_pipe = gp.Equation(m, "need_pipe", domain=[n, to])
    need_pipe[pipe[n, to]] = flow[n, to] <= max_flow[n, to] * build[n, to]

    # Objective
    def power(size: gp.Variable, exponent: float) -> gp.Expression:
        return gp.math.rpower(size + data.smallest, exponent)

    invest = gp.Sum(t[n], investment[n] * power(through[n], data.unit_exponent))
    invest += gp.Sum(
        pipe[n, to],
        data.pipe_fixed * build[n, to]
        + data.pipe_factor * power(flow[n, to], data.pipe_exponent),
    )
    run = data.water_price * gp.Sum(pipe[FRESH, to], flow[FRESH, to])
    run += gp.Sum(t[n], operating[n] * through[n])
    run += data.pumping * gp.Sum(pipe[n, to], flow[n, to])
    return gp.Model(
        m,
        "process_water_network",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=data.yearly_share * invest + data.hours * run,
    )


def solve(model: gp.Model, starts: int = 100) -> list[float]:
    """Solve the model, and return the costs of the relaxed model for all starts.

    The fixed cost of a pipe is small, so the relaxed model without whole numbers is
    nearly the same and much faster. We solve it from random start values, and then
    solve the real model from its best solution.
    """
    m = model.container
    n, to, p, t, j = m["n"], m["to_node"], m["p"], m["t"], m["j"]
    pipe, flow, build = m["pipe"], m["flow"], m["build"]
    through, after = m["through"], m["after"]

    best, costs = None, []
    model.problem = gp.Problem.RMINLP
    for _ in range(starts):
        flow.l[pipe[n, to]] = gp.math.uniform(0, 0.3) * m["max_flow"][n, to]
        build.l[pipe[n, to]] = 0.5
        through.l[t[n]] = 0.4 * gp.Sum(p, m["need"][p])
        after.l[n, j] = gp.math.uniform(0, 20)
        after.l[FRESH, j] = 0
        model.solve(solver="CONOPT")
        if model.status != gp.ModelStatus.OptimalLocal:
            continue
        costs.append(model.objective_value)
        if model.objective_value == min(costs):
            best = [(x, x.records) for x in (flow, build, through, after)]

    if best is None:
        raise RuntimeError("No solution of the relaxed model found")
    for variable, records in best:
        variable.setRecords(records)
    model.problem = gp.Problem.MINLP
    model.solve(solver="SBB", options=gp.Options(relative_optimality_gap=0))
    return costs


def main() -> None:
    model = build_model(load(*sys.argv[1:]))
    solve(model)

    if model.status != gp.ModelStatus.Integer:
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:,.2f} $ in a year")
    for (start, end), flow in model.container["flow"].toDict().items():
        if flow > 1e-6:
            print(f"{start} to {end}: {flow:.2f} t/h")


if __name__ == "__main__":
    main()
