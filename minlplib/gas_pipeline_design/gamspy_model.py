"""Gas pipeline design: the cheapest pipes and compressors for a line with two ends."""

import itertools
import sys

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.gas_pipeline_design.data_loader import Data, load

STARTS = 20


def name_segments(data: Data) -> dict[str, list[str]]:
    """Name the segments of each line."""
    return {
        line: [f"{line}-{number + 1}" for number in range(count)]
        for line, count in data.lines.items()
    }


def build_model(data: Data, start: pd.DataFrame) -> gp.Model:
    """Build the model. The start has one row for each segment."""
    m = gp.Container()
    segments = name_segments(data)
    trunk = segments["trunk"]
    branches = {line: names for line, names in segments.items() if line != "trunk"}

    # Each segment starts with a compressor, but the branches start with a common one.
    stations = {name: name for names in segments.values() for name in names}
    stations.update({names[0]: "junction" for names in branches.values()})
    order = [*itertools.pairwise(trunk)]
    for names in branches.values():
        order += [(trunk[-1], names[0]), *itertools.pairwise(names)]

    # Sets
    i = gp.Set(m, "i", records=list(stations), description="segments of pipe")
    h = gp.Alias(m, "h", i)
    j = gp.Set(
        m, "j", records=list(dict.fromkeys(stations.values())), description="stations"
    )
    after = gp.Set(
        m,
        "after",
        domain=[j, i],
        records=[(station, name) for name, station in stations.items()],
        description="segments that start at a station",
    )
    follows = gp.Set(
        m, "follows", domain=[h, i], records=order, description="i comes after h"
    )
    first = gp.Set(m, "first", domain=i, records=trunk[:1], description="first segment")
    inner = gp.Set(
        m,
        "inner",
        domain=i,
        records=sorted({name for name, _ in order}),
        description="segments that aren't the last of a branch",
    )
    b = gp.Set(m, "b", records=list(branches), description="branches")
    path = gp.Set(
        m,
        "path",
        domain=[b, i],
        records=[(line, name) for line in branches for name in trunk + branches[line]],
        description="segments from the start to the end of a branch",
    )

    # Parameters
    distance = gp.Parameter(
        m,
        "distance",
        domain=b,
        records=list(data.lengths.items()),
        description="miles to the end of a branch",
    )
    widest = gp.Parameter(
        m,
        "widest",
        domain=i,
        records=[
            (name, data.widest[line]) for line in segments for name in segments[line]
        ],
        description="largest diameter",
    )
    end_pressure = gp.Parameter(
        m,
        "end_pressure",
        domain=i,
        records=[(branches[b][-1], value) for b, value in data.end_pressures.items()],
        description="pressure at the end of a branch",
    )

    # Variables
    length = gp.Variable(m, "length", domain=i, description="miles")
    length.lo[i], length.up[i] = data.segment_lengths
    diameter = gp.Variable(m, "diameter", domain=i, description="inches")
    diameter.lo[i] = data.thinnest
    diameter.up[i] = widest[i]
    flow = gp.Variable(
        m, "flow", domain=i, description="million cubic feet of gas a day"
    )
    flow.lo[i], flow.up[i] = data.flows
    high = gp.Variable(m, "high", domain=i, description="pressure at the start (psi)")
    low = gp.Variable(m, "low", domain=i, description="pressure at the end (psi)")
    for pressure in (high, low):
        pressure.lo[i], pressure.up[i] = data.pressures
    for variable in (length, diameter, flow, high, low):
        level = gp.Parameter(
            m, f"{variable.name}_start", domain=i, records=start[variable.name]
        )
        variable.l[i] = level[i]
    low.fx[i].where[end_pressure[i] > 0] = end_pressure[i]
    ratio = gp.Variable(
        m, "ratio", domain=j, description="pressure after and before the station"
    )
    ratio.lo[j], ratio.up[j] = 1, data.highest_ratio
    build = gp.Variable(
        m, "build", type="binary", domain=j, description="the station has a compressor"
    )
    power = gp.Variable(
        m, "power", type="positive", domain=j, description="horsepower of a compressor"
    )

    # Equations
    pipe = gp.Equation(m, "pipe", domain=i, description="flow and loss of pressure")
    pipe[i] = length[i] * gp.math.sqr(flow[i]) == (
        data.pipe_factor**2
        * diameter[i] ** (16 / 3)
        * (gp.math.sqr(high[i]) - gp.math.sqr(low[i]))
    )
    reach = gp.Equation(m, "reach", domain=b, description="a branch reaches its end")
    reach[b] = gp.Sum(path[b, i], length[i]) == distance[b]

    pressure_before = data.start_pressure * gp.Number(1).where[first[i]] + gp.Sum(
        follows[h, i], low[h]
    )
    raise_pressure = gp.Equation(
        m, "raise_pressure", domain=[j, i], description="pressure after a station"
    )
    raise_pressure[after[j, i]] = high[i] == ratio[j] * pressure_before
    need_compressor = gp.Equation(
        m, "need_compressor", domain=j, description="only a compressor adds pressure"
    )
    need_compressor[j] = ratio[j] <= 1 + (data.highest_ratio - 1) * build[j]

    use = data.fuel * gp.Sum(j, build[j].where[after[j, i]])
    supply = gp.Equation(m, "supply", domain=i, description="gas in the first segment")
    supply[first[i]] = flow[i] == data.start_flow * (1 - use)
    balance = gp.Equation(m, "balance", domain=h, description="gas at a station")
    balance[inner[h]] = gp.Sum(follows[h, i], flow[i]) == flow[h] * (
        1 - data.fuel * gp.Sum(j, build[j].where[gp.Sum(follows[h, i], after[j, i])])
    )

    exponent = (data.heat_ratio - 1) / data.heat_ratio
    work = gp.Equation(m, "work", domain=j, description="power of a compressor")
    work[j] = power[j] == (
        data.power_factor
        / exponent
        * data.temperature
        * gp.Sum(after[j, i], flow[i])
        * (ratio[j] ** (data.compressibility * exponent) - 1)
    )

    return gp.Model(
        m,
        "gas_pipeline_design",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(i, data.pipe_cost * length[i] * diameter[i])
        + gp.Sum(j, data.power_cost * power[j] + data.compressor_cost * build[j]),
    )


def choose_starts(data: Data, count: int) -> list[pd.DataFrame]:
    """Choose random starts, always the same ones."""
    random = np.random.default_rng(0)
    segments = name_segments(data)
    names = [name for line in segments.values() for name in line]
    limits = {
        "length": (data.segment_lengths[0], 100),
        "diameter": (data.thinnest, min(data.widest.values())),
        "flow": data.flows,
        "high": data.pressures,
        "low": data.pressures,
    }
    return [
        pd.DataFrame(
            {
                name: random.uniform(low, high, len(names))
                for name, (low, high) in limits.items()
            },
            index=names,
        )
        for _ in range(count)
    ]


def solve(data: Data, starts: list[pd.DataFrame]) -> gp.Model:
    """Solve the model from each start and return it with the best solution."""
    best = None
    for start in starts:
        model = build_model(data, start)
        model.solve()
        solved = model.status in (
            gp.ModelStatus.Integer,
            gp.ModelStatus.OptimalLocal,
            gp.ModelStatus.OptimalGlobal,
        )
        if solved and (best is None or model.objective_value < best.objective_value):
            best = model
    if best is None:
        sys.exit("No solution found")
    return best


def main() -> None:
    data = load()
    model = solve(data, choose_starts(data, STARTS))

    print(f"Cost per year: {model.objective_value:,.0f} dollars")
    for names in (["length", "diameter", "flow", "high", "low"], ["ratio", "power"]):
        columns = {name: model.container[name].toDict() for name in names}
        print(pd.DataFrame(columns).round(2))


if __name__ == "__main__":
    main()
