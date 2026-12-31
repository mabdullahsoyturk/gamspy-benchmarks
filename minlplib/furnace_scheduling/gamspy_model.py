"""Furnace scheduling: a cycle of runs and cleanings with the highest daily profit."""

import math
import sys

import gamspy as gp

from minlplib.furnace_scheduling.data_loader import Data, load


def build_model(data: Data, tangents: int = 200) -> gp.Model:
    m = gp.Container()

    # Every feed needs furnace time and at least one cleaning in a cycle. This limits
    # the number of cycles in a day.
    idle = len(data.speed) - (data.least_flow / data.speed.max()).sum()
    most_cycles = idle / data.changeover.min().sum()

    # The tangents touch the profit curve at run lengths from a few hours to the longest
    # possible run.
    growth = (data.most_days / 0.3) ** (1 / (tangents - 1))
    lengths = [(number, 0.3 * growth ** (number - 1)) for number in range(1, tangents)]
    lengths.append((tangents, data.most_days))

    # Sets
    f = gp.Set(m, "f", records=data.speed.index, description="furnaces")
    j = gp.Set(m, "j", records=data.speed.columns, description="feeds")
    n = gp.Set(
        m, "n", records=range(1, data.most_runs + 1), description="numbers of runs"
    )
    k = gp.Set(m, "k", records=range(1, tangents + 1), description="tangents")

    # Parameters
    def table(name: str, description: str) -> gp.Parameter:
        return gp.Parameter(
            m,
            name,
            domain=[f, j],
            records=getattr(data, name),
            uels_on_axes=True,
            description=description,
        )

    changeover = table("changeover", "days to clean before a run")
    speed = table("speed", "tons processed in a day")
    lasting = table("lasting", "part that is converted at any time")
    fading = table("fading", "part that a clean furnace converts in addition")
    decay = table("decay", "how fast that addition fades")
    price = table("price", "value of a converted ton")
    cleaning_cost = table("cleaning_cost", "cost of a cleaning")
    least_flow = gp.Parameter(
        m, "least_flow", domain=j, records=data.least_flow, description="least tons"
    )
    most_flow = gp.Parameter(
        m, "most_flow", domain=j, records=data.most_flow, description="most tons"
    )
    length = gp.Parameter(
        m, "length", domain=k, records=lengths, description="run length at tangent k"
    )

    # Variables. All of them except the binary ones are averages for one day.
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[f, j, n],
        description="1 if furnace f makes n runs with feed j in a cycle",
    )
    cycles = gp.Variable(
        m, "cycles", type="positive", description="part of a cycle done in a day"
    )
    active = gp.Variable(
        m,
        "active",
        type="positive",
        domain=[f, j, n],
        description="same as cycles if furnace f makes n runs with feed j, otherwise 0",
    )
    runs = gp.Variable(
        m, "runs", type="positive", domain=[f, j], description="runs in a day"
    )
    busy = gp.Variable(
        m, "busy", type="positive", domain=[f, j], description="part of a day in runs"
    )
    fresh = gp.Variable(
        m,
        "fresh",
        type="positive",
        domain=[f, j],
        description="part of a day that would convert as much of the fading part",
    )
    cycles.up[...] = most_cycles

    # Equations
    one_number = gp.Equation(
        m, "one_number", domain=[f, j], description="at most one number of runs"
    )
    one_number[f, j] = gp.Sum(n, choose[f, j, n]) <= 1

    # The next three constraints make active the product of cycles and choose.
    active_chosen = gp.Equation(
        m, "active_chosen", domain=[f, j, n], description="only the chosen number"
    )
    active_chosen[f, j, n] = active[f, j, n] <= most_cycles * choose[f, j, n]
    active_max = gp.Equation(
        m, "active_max", domain=[f, j], description="at most the cycles in a day"
    )
    active_max[f, j] = gp.Sum(n, active[f, j, n]) <= cycles
    active_min = gp.Equation(
        m, "active_min", domain=[f, j, n], description="all cycles if chosen"
    )
    active_min[f, j, n] = active[f, j, n] >= cycles - most_cycles * (
        1 - choose[f, j, n]
    )

    used = gp.Sum(n, active[f, j, n])
    count_runs = gp.Equation(
        m, "count_runs", domain=[f, j], description="runs in a day"
    )
    count_runs[f, j] = runs[f, j] == (
        gp.Sum(n, n.val * active[f, j, n]) + data.unused_runs * (cycles - used)
    )

    only_with_runs = gp.Equation(
        m, "only_with_runs", domain=[f, j], description="a feed needs a run"
    )
    only_with_runs[f, j] = busy[f, j] <= data.most_days * used

    furnace_time = gp.Equation(
        m, "furnace_time", domain=f, description="a day has runs and cleanings"
    )
    furnace_time[f] = gp.Sum(j, busy[f, j] + changeover[f, j] * runs[f, j]) <= 1

    processed = gp.Sum(f, speed[f, j] * busy[f, j])
    min_flow = gp.Equation(
        m, "min_flow", domain=j, description="the least amount is processed"
    )
    min_flow[j] = processed >= least_flow[j]
    max_flow = gp.Equation(
        m, "max_flow", domain=j, description="no more than what arrives"
    )
    max_flow[j] = processed <= most_flow[j]

    # In a run of d days, the fading part converts as much as a clean furnace would in
    # (1 - exp(-decay * d)) / decay days. For all runs together, this is a concave
    # function of runs and busy, so its tangents bound it from above.
    left = gp.math.exp(-decay[f, j] * length[k])
    tangent = gp.Equation(
        m, "tangent", domain=[f, j, k], description="tangent k of the profit curve"
    )
    tangent[f, j, k] = (
        decay[f, j] * fresh[f, j]
        <= (1 - left - decay[f, j] * length[k] * left) * runs[f, j]
        + decay[f, j] * left * busy[f, j]
    )

    converted = speed[f, j] * (lasting[f, j] * busy[f, j] + fading[f, j] * fresh[f, j])
    return gp.Model(
        m,
        "furnace_scheduling",
        equations=m.getEquations(),
        problem="MIP",
        sense="max",
        objective=gp.Sum(
            [f, j], price[f, j] * converted - cleaning_cost[f, j] * runs[f, j]
        ),
    )


def solve(model: gp.Model) -> None:
    # A binary variable that is slightly off would give a run that costs almost nothing.
    model.solve(
        solver="cplex",
        options=gp.Options(relative_optimality_gap=0),
        solver_options={"epint": 0},
    )


def get_profit(data: Data, model: gp.Model) -> float:
    """Return the exact daily profit of the solution, without the tangents."""
    runs = model.container["runs"].toDict()
    busy = model.container["busy"].toDict()
    profit = 0
    for f, j in busy:
        decay = data.decay.at[f, j]
        fresh = 0
        if busy[f, j] > 0:
            days = busy[f, j] / runs[f, j]
            fresh = runs[f, j] * (1 - math.exp(-decay * days)) / decay
        converted = data.speed.at[f, j] * (
            data.lasting.at[f, j] * busy[f, j] + data.fading.at[f, j] * fresh
        )
        cleaning = data.cleaning_cost.at[f, j] * runs[f, j]
        profit += data.price.at[f, j] * converted - cleaning
    return profit


def main(name: str = "csched1") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No optimum found: {model.status.name}")

    cycle = 1 / model.container["cycles"].toValue()
    busy = model.container["busy"].toDict()
    print(f"Daily profit: {get_profit(data, model):,.0f}")
    print(f"No schedule earns more than {model.objective_value:,.0f}")
    print(f"Days of a cycle: {cycle:.1f}")
    for (f, j, n), chosen in model.container["choose"].toDict().items():
        if chosen > 0.5:
            days = busy[f, j] * cycle / int(n)
            print(f"{f}, feed {j}: {n} runs of {days:.1f} days")


if __name__ == "__main__":
    main(*sys.argv[1:])
