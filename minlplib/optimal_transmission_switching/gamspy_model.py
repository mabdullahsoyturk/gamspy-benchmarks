"""Optimal transmission switching: also decide which power lines are switched off."""

import sys

import gamspy as gp

from minlplib.ac_optimal_power_flow.data_loader import Data, load

# A change of one line has to save at least this much.
LEAST_SAVING = 1e-3


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    sin, cos, sqr = gp.math.sin, gp.math.cos, gp.math.sqr
    buses, generators, arcs = data.buses, data.generators, data.arcs

    # Sets
    i = gp.Set(m, "i", records=buses.index, description="buses")
    j = gp.Alias(m, "j", i)
    g = gp.Set(m, "g", records=generators.index, description="generators")
    k = gp.Set(m, "k", records=arcs["line"].unique(), description="lines")
    arc = gp.Set(
        m,
        "arc",
        domain=[k, i, j],
        records=arcs[["line", "start", "end"]],
        description="line k seen from bus i, with bus j at the other end",
    )
    at = gp.Set(
        m,
        "at",
        domain=[g, i],
        records=list(generators["bus"].items()),
        description="bus of a generator",
    )

    # Parameters
    def bus_parameter(name: str, description: str) -> gp.Parameter:
        return gp.Parameter(
            m, name, domain=i, records=buses[name], description=description
        )

    def generator_parameter(name: str, description: str) -> gp.Parameter:
        return gp.Parameter(
            m, name, domain=g, records=generators[name], description=description
        )

    def arc_parameter(name: str, description: str) -> gp.Parameter:
        return gp.Parameter(
            m,
            name,
            domain=[k, i, j],
            records=arcs[["line", "start", "end", name]],
            description=description,
        )

    demand_p = bus_parameter("demand_p", "active power")
    demand_q = bus_parameter("demand_q", "reactive power")
    shunt_g = bus_parameter("shunt_g", "conductance of a shunt")
    shunt_b = bus_parameter("shunt_b", "susceptance of a shunt")
    square = generator_parameter("square", "cost factor")
    linear = generator_parameter("linear", "cost factor")
    fixed = generator_parameter("fixed", "cost")
    own_g = arc_parameter("own_g", "conductance for the voltage at this end")
    own_b = arc_parameter("own_b", "susceptance for the voltage at this end")
    other_g = arc_parameter("other_g", "conductance for the voltage at the other end")
    other_b = arc_parameter("other_b", "susceptance for the voltage at the other end")
    limit = gp.Parameter(
        m, "limit", domain=k, records=data.limits, description="power of a line"
    )

    # Variables
    voltage = gp.Variable(m, "voltage", domain=i, description="size of the voltage")
    angle = gp.Variable(m, "angle", domain=i, description="angle of the voltage")
    make_p = gp.Variable(m, "make_p", domain=g, description="active power")
    make_q = gp.Variable(m, "make_q", domain=g, description="reactive power")
    flow_p = gp.Variable(m, "flow_p", domain=[k, i, j], description="active power")
    flow_q = gp.Variable(m, "flow_q", domain=[k, i, j], description="reactive power")
    voltage.lo[i] = bus_parameter("least_voltage", "limit")[i]
    voltage.up[i] = bus_parameter("most_voltage", "limit")[i]
    make_p.lo[g] = generator_parameter("least_p", "limit")[g]
    make_p.up[g] = generator_parameter("most_p", "limit")[g]
    make_q.lo[g] = generator_parameter("least_q", "limit")[g]
    make_q.up[g] = generator_parameter("most_q", "limit")[g]
    angle.fx[data.reference] = 0
    use = gp.Variable(m, "use", type="binary", domain=k, description="1 if line is on")
    # The solver starts with all lines on and the same voltage at each bus.
    voltage.l[i] = 1
    use.l[k] = 1

    # Equations. A line that is off has no flow.
    apart = angle[i] - angle[j]
    product = voltage[i] * voltage[j]
    flow_of_p = gp.Equation(m, "flow_of_p", domain=[k, i, j], description="AC power")
    flow_of_p[arc[k, i, j]] = flow_p[arc] == use[k] * (
        own_g[arc] * sqr(voltage[i])
        + product * (other_g[arc] * cos(apart) + other_b[arc] * sin(apart))
    )
    flow_of_q = gp.Equation(m, "flow_of_q", domain=[k, i, j], description="AC power")
    flow_of_q[arc[k, i, j]] = flow_q[arc] == use[k] * (
        -own_b[arc] * sqr(voltage[i])
        + product * (other_g[arc] * sin(apart) - other_b[arc] * cos(apart))
    )
    balance_p = gp.Equation(m, "balance_p", domain=i, description="at each bus")
    balance_p[i] = gp.Sum(at[g, i], make_p[g]) - demand_p[i] == shunt_g[i] * sqr(
        voltage[i]
    ) + gp.Sum(arc[k, i, j], flow_p[arc])
    balance_q = gp.Equation(m, "balance_q", domain=i, description="at each bus")
    balance_q[i] = gp.Sum(at[g, i], make_q[g]) - demand_q[i] == -shunt_b[i] * sqr(
        voltage[i]
    ) + gp.Sum(arc[k, i, j], flow_q[arc])
    if not data.limits.empty:
        line_limit = gp.Equation(
            m, "line_limit", domain=[k, i, j], description="apparent power"
        )
        line_limit[arc[k, i, j]].where[limit[k] > 0] = sqr(flow_p[arc]) + sqr(
            flow_q[arc]
        ) <= sqr(limit[k])

    # Objective. The cost factors are for megawatts.
    power = data.base * make_p[g]
    return gp.Model(
        m,
        "optimal_transmission_switching",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(g, square[g] * sqr(power) + linear[g] * power + fixed[g]),
    )


def solve(model: gp.Model) -> tuple[float, set[str]]:
    """Return the best cost and the lines that are off. The model has this solution.

    The search starts with all lines on. Each round tries to switch every single line on
    or off, and keeps the best change.
    """
    m = model.container
    k, use = m["k"], m["use"]
    lines = k.toList()
    is_on = gp.Parameter(m, "is_on", domain=k, description="1 if a line is on")

    def compute_cost(off: set[str]) -> float:
        is_on.setRecords([(line, int(line not in off)) for line in lines])
        use.fx[k] = is_on[k]
        model.solve(solver="SBB")
        solved = model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.Integer)
        return model.objective_value if solved else float("inf")

    off = set()
    cost = compute_cost(off)
    while True:
        costs = {line: compute_cost(off ^ {line}) for line in lines}
        line = min(costs, key=costs.get)
        if costs[line] >= cost - LEAST_SAVING:
            break
        cost, off = costs[line], off ^ {line}
    return compute_cost(off), off


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "example-congested"
    data = load(name, simple="simple" in sys.argv[2:])
    model = build_model(data)
    cost, off = solve(model)

    if cost == float("inf"):
        sys.exit("No solution found")

    print(f"Cost: {cost:,.2f}")
    m = model.container
    ends = data.arcs.drop_duplicates("line").set_index("line")
    names = [f"{ends['start'][line]} to {ends['end'][line]}" for line in sorted(off)]
    print(f"Lines that are off: {', '.join(names) or 'none'}")
    for generator, power in m["make_p"].toDict().items():
        print(f"{generator}: {data.base * power:.1f} MW")


if __name__ == "__main__":
    main()
