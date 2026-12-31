"""Find the inputs of a trained network that give the smallest output."""

import sys

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.kolmogorov_arnold_network.data_loader import Data, load

STARTS = 20
LEAST_IMPROVEMENT = 1e-6


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    activations, pieces, inputs = data.activations, data.pieces, data.inputs

    # Sets
    n = gp.Set(m, "n", records=[*inputs.index, *data.bias.index], description="nodes")
    first = gp.Set(
        m, "first", domain=n, records=inputs.index, description="nodes for the inputs"
    )
    a = gp.Set(m, "a", records=activations.index, description="activations")
    p = gp.Set(
        m, "p", records=pieces.index.unique(level=1), description="pieces of a spline"
    )
    leaves = gp.Set(
        m,
        "leaves",
        domain=[a, n],
        records=activations["start"].reset_index(),
        description="activation starts at this node",
    )
    enters = gp.Set(
        m,
        "enters",
        domain=[a, n],
        records=activations["end"].reset_index(),
        description="activation ends at this node",
    )

    # Parameters
    bias = gp.Parameter(
        m,
        "bias",
        domain=n,
        records=data.bias.reset_index(),
        description="added at a node",
    )
    base = gp.Parameter(
        m,
        "base",
        domain=a,
        records=activations["base"].reset_index(),
        description="factor of the base function",
    )
    start, length, c0, c1, c2, c3 = (
        gp.Parameter(
            m,
            name,
            domain=[a, p],
            records=pieces[column].reset_index(),
            description=text,
        )
        for name, column, text in (
            ("start", "start", "of a piece"),
            ("length", "length", "of a piece"),
            ("c0", "c0", "constant part of the polynomial"),
            ("c1", "c1", "factor of the share"),
            ("c2", "c2", "factor of its square"),
            ("c3", "c3", "factor of its cube"),
        )
    )

    # Variables
    value = gp.Variable(m, "value", domain=n, description="of a node")
    result = gp.Variable(m, "result", domain=a, description="of an activation")
    use = gp.Variable(
        m, "use", type="binary", domain=[a, p], description="value is in this piece"
    )
    share = gp.Variable(
        m,
        "share",
        type="positive",
        domain=[a, p],
        description="position in the piece that is used, from 0 to 1",
    )
    for side, column in (("lo", "least"), ("up", "most")):
        scaled = (inputs[column] - inputs["mean"]) / inputs["deviation"]
        limit = gp.Parameter(
            m,
            f"{column}_input",
            domain=n,
            records=scaled.reset_index(),
            description="limit of the scaled input",
        )
        getattr(value, side)[first[n]] = limit[n]

    # Equations
    x = gp.Sum(leaves[a, n], value[n])
    one_piece = gp.Equation(
        m, "one_piece", domain=a, description="each value is in one piece"
    )
    one_piece[a] = gp.Sum(p, use[a, p]) == 1
    position = gp.Equation(
        m, "position", domain=a, description="the share belongs to the value"
    )
    position[a] = x == gp.Sum(p, start[a, p] * use[a, p] + length[a, p] * share[a, p])
    in_piece = gp.Equation(
        m, "in_piece", domain=[a, p], description="other pieces have the share 0"
    )
    in_piece[a, p] = share[a, p] <= use[a, p]
    activate = gp.Equation(
        m, "activate", domain=a, description="base function and spline"
    )
    activate[a] = result[a] == base[a] * x / (1 + gp.math.exp(-x)) + gp.Sum(
        p,
        c0[a, p] * use[a, p]
        + c1[a, p] * share[a, p]
        + c2[a, p] * gp.math.sqr(share[a, p])
        + c3[a, p] * gp.math.power(share[a, p], 3),
    )
    collect = gp.Equation(
        m, "collect", domain=n, description="a node adds the results of activations"
    )
    collect[n].where[~first[n]] = value[n] == bias[n] + gp.Sum(enters[a, n], result[a])

    # Objective
    return gp.Model(
        m,
        "kolmogorov_arnold_network",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=data.mean + data.deviation * value["output"],
    )


def find_levels(data: Data, inputs: pd.Series) -> dict[str, pd.Series]:
    """Compute the network for these inputs.

    Return the value of each node, the result of each activation, and the number and the
    share of the piece that each activation uses.
    """
    scaled = (inputs - data.inputs["mean"]) / data.inputs["deviation"]
    values = {**scaled, **data.bias}
    results, numbers, shares = {}, {}, {}
    # The activations are in the order of the layers.
    for name, (start, end, base) in data.activations.iterrows():
        x = values[start]
        pieces = data.pieces.loc[name]
        number = max((pieces["start"] <= x).sum(), 1)
        row = pieces.iloc[number - 1]
        numbers[name] = number
        shares[name] = min((x - row["start"]) / row["length"], 1)
        spline = np.polyval(row[["c3", "c2", "c1", "c0"]], shares[name])
        results[name] = base * x / (1 + np.exp(-x)) + spline
        values[end] += results[name]
    levels = {"value": values, "result": results, "number": numbers, "share": shares}
    return {name: pd.Series(level) for name, level in levels.items()}


def solve(model: gp.Model, data: Data, starts: int = STARTS) -> pd.Series:
    """Find a good solution from random starts, and return its inputs."""
    m = model.container
    n, a, p = m["n"], m["a"], m["p"]
    piece_count = len(p)
    start_value = gp.Parameter(m, "start_value", domain=n, description="at the start")
    start_result = gp.Parameter(m, "start_result", domain=a, description="at the start")
    start_share = gp.Parameter(m, "start_share", domain=[a, p], description="in piece")
    is_used = gp.Parameter(m, "is_used", domain=[a, p], description="piece is used")

    def solve_pieces(number: pd.Series, share: pd.Series) -> float:
        """Return the smallest output for these pieces, or infinity."""
        used = [(name, f"piece-{piece}") for name, piece in number.items()]
        is_used.setRecords([(*key, 1) for key in used])
        start_share.setRecords(
            [(*key, level) for key, level in zip(used, share, strict=True)]
        )
        m["use"].fx[a, p] = is_used[a, p]
        m["share"].l[a, p] = start_share[a, p]
        model.solve(solver="SBB")
        solved = model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.Integer)
        return model.objective_value if solved else float("inf")

    def descend(inputs: pd.Series) -> float:
        """Find a local optimum from these inputs, and return its output.

        If a value is at the end of its piece after a solve, it goes on in the next
        piece. This stops when it doesn't help anymore.
        """
        levels = find_levels(data, inputs)
        start_value.setRecords(levels["value"].reset_index())
        start_result.setRecords(levels["result"].reset_index())
        m["value"].l[n] = start_value[n]
        m["result"].l[a] = start_result[a]
        number, share = levels["number"], levels["share"]
        output = solve_pieces(number, share)
        while output < float("inf"):
            positions = m["share"].toDense()
            share = pd.Series(positions.max(axis=1), index=number.index)
            up = (share > 1 - 1e-7) & (number < piece_count)
            down = (share < 1e-7) & (number > 1)
            number = number + up.astype(int) - down.astype(int)
            share = share.mask(up, 0).mask(down, 1)
            before, output = output, solve_pieces(number, share)
            if output > before - LEAST_IMPROVEMENT:
                return min(output, before)
        return output

    rng = np.random.default_rng(1)
    best, best_inputs = float("inf"), None
    for _ in range(starts):
        least, most = data.inputs["least"], data.inputs["most"]
        output = descend(pd.Series(rng.uniform(least, most), index=least.index))
        if output < best:
            best, best_inputs = output, get_inputs(model, data)
    if best_inputs is None:
        sys.exit("No solution found")
    # Go back to the best solution.
    if descend(best_inputs) > best + 10 * LEAST_IMPROVEMENT:
        raise RuntimeError("The solver didn't stay at the best solution")
    return best_inputs


def get_inputs(model: gp.Model, data: Data) -> pd.Series:
    value = model.container["value"].toDict()
    scaled = pd.Series({name: value[name] for name in data.inputs.index})
    return data.inputs["mean"] + data.inputs["deviation"] * scaled


def main() -> None:
    data = load(*sys.argv[1:2])
    model = build_model(data)
    inputs = solve(model, data)

    print(f"Smallest output: {model.objective_value:.6f}")
    for name, value in inputs.items():
        print(f"{name}: {value:.6f}")


if __name__ == "__main__":
    main()
