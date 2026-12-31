"""Gas transmission: the cheapest way to supply the towns of Belgium with gas."""

import math
import sys

import gamspy as gp
import pandas as pd

from minlplib.gas_transmission_in_belgium.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    towns, pipes = data.towns, data.pipes

    # Sets
    i = gp.Set(m, "i", records=towns.index, description="towns")
    a = gp.Set(m, "a", records=pipes.index, description="pipes")
    compressor = gp.Set(
        m,
        "compressor",
        domain=a,
        records=pipes.index[pipes["compressor"]],
        description="pipes with a compressor",
    )
    starts, ends = (
        gp.Set(
            m,
            f"{side}s",
            domain=[a, i],
            records=list(pipes[side].items()),
            description=f"town at the {side} of a pipe",
        )
        for side in ("start", "end")
    )

    # Parameters
    def town_parameter(name: str, values: pd.Series, description: str) -> gp.Parameter:
        return gp.Parameter(m, name, domain=i, records=values, description=description)

    price = town_parameter("price", towns["price"], "price of gas")
    least_supply = town_parameter(
        "least_supply", towns["least_supply"], "least supply minus demand"
    )
    most_supply = town_parameter(
        "most_supply", towns["most_supply"], "most supply minus demand"
    )
    least_square = town_parameter(
        "least_square", towns["least_pressure"] ** 2, "smallest squared pressure"
    )
    most_square = town_parameter(
        "most_square", towns["most_pressure"] ** 2, "largest squared pressure"
    )
    capacity = gp.Parameter(
        m,
        "capacity",
        domain=a,
        records=compute_capacity(data),
        description="squared flow for a difference of 1 between squared pressures",
    )

    # Variables
    supply = gp.Variable(m, "supply", domain=i, description="supply minus demand")
    supply.lo[i], supply.up[i] = least_supply[i], most_supply[i]
    square = gp.Variable(m, "square", domain=i, description="squared pressure")
    square.lo[i], square.up[i] = least_square[i], most_square[i]
    flow = gp.Variable(
        m, "flow", domain=a, description="flow, negative from the end to the start"
    )
    flow.lo[compressor[a]] = 0
    flow.l[a] = 1  # the flow equation has no slope at 0

    # Equations
    balance = gp.Equation(m, "balance", domain=i, description="no gas gets lost")
    balance[i] = supply[i] + gp.Sum(ends[a, i], flow[a]) == gp.Sum(
        starts[a, i], flow[a]
    )
    drop = gp.Sum(starts[a, i], square[i]) - gp.Sum(ends[a, i], square[i])
    pipe_flow = gp.Equation(
        m, "pipe_flow", domain=a, description="gas flows to the lower pressure"
    )
    pipe_flow[a].where[~compressor[a]] = (
        gp.math.sign_power(flow[a], 2) == capacity[a] * drop
    )
    compressor_flow = gp.Equation(
        m, "compressor_flow", domain=a, description="a compressor can add pressure"
    )
    compressor_flow[compressor[a]] = -gp.math.sqr(flow[a]) >= capacity[a] * drop

    return gp.Model(
        m,
        "gas_transmission_in_belgium",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(i, price[i] * supply[i]),
    )


def compute_capacity(data: Data) -> pd.Series:
    """Compute how well gas flows through each pipe (Weymouth's equation)."""
    diameter, length = data.pipes["diameter"], data.pipes["length"]
    friction = (2 * (3.7 * diameter / data.roughness).map(math.log10)) ** -2
    return (
        96.07483e-15
        * diameter**5
        / (friction * data.compressibility * data.temperature * length * data.density)
    )


def main() -> None:
    data = load()
    model = build_model(data)
    model.solve()

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimal solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:.4f}")
    supply, square = (model.container[name].toDict() for name in ("supply", "square"))
    for town in data.towns.index:
        pressure = max(square[town], 0) ** 0.5
        print(f"{town}: supply {supply[town]:.3f}, pressure {pressure:.1f} bar")
    flow = model.container["flow"].toDict()
    for pipe, row in data.pipes.iterrows():
        print(f"Pipe {pipe}, {row['start']} to {row['end']}: {flow[str(pipe)]:.3f}")


if __name__ == "__main__":
    main()
