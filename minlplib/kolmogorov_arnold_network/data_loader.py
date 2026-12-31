"""Data of a trained Kolmogorov-Arnold network.

Each file is a network as text in the JSON format. An activation has the key
"layer,end,start", and the numbers of its spline have a fourth number:

- `width`: number of nodes in each layer
- `degree`: degree of the splines
- `knots_dict`, `coefs_dict`: knots and coefficients of the spline of an activation
- `scale_sp_dict`, `scale_base_dict`: factors of the spline and of the base function
- `biases_dict`: number that is added at each node after the first layer
- `mean_input_dict`, `std_input_dict`, `mean_output_dict`, `std_output_dict`: numbers
  that scale the inputs and the output
"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from common.instances import locate, names

HERE = Path(__file__).parent


@dataclass(frozen=True)
class Data:
    inputs: pd.DataFrame  # least and most value of each input, mean and deviation
    bias: pd.Series  # of each node after the first layer, in the order of the layers
    activations: pd.DataFrame  # start, end and factor of the base function
    # The spline of each activation in each piece between two knots: start and length
    # of the piece, and four coefficients. The polynomial is a function of the share of
    # the piece, which is 0 at its start and 1 at its end.
    pieces: pd.DataFrame
    mean: float  # of the output
    deviation: float


def load(name: str = "Peaks_H1_N2_G3") -> Data:
    network = json.loads(locate(HERE, name).read_text())
    width, degree = network["width"], network["degree"]
    if degree != 3:
        raise ValueError(f"The splines of {name} don't have the degree 3")
    # The networks learned these functions for these inputs.
    most = 3 if name.startswith("Peaks") else 2.048
    inputs = pd.DataFrame(
        {"mean": network["mean_input_dict"], "deviation": network["std_input_dict"]}
    )
    inputs.index = pd.Index([f"input-{int(number) + 1}" for number in inputs.index])
    inputs["least"], inputs["most"] = -most, most

    nodes = [list(inputs.index)]
    for layer, count in enumerate(width[1:-1], start=1):
        nodes.append([f"node-{layer}-{number}" for number in range(1, count + 1)])
    nodes.append(["output"])
    bias = {
        node: network["biases_dict"][f"{layer},{number}"]
        for layer, ends in enumerate(nodes[1:])
        for number, node in enumerate(ends)
    }

    activations, pieces = {}, {}
    for key, base in network["scale_base_dict"].items():
        layer, end, start = map(int, key.split(","))
        name = f"{nodes[layer][start]} to {nodes[layer + 1][end]}"
        activations[name] = (nodes[layer][start], nodes[layer + 1][end], base)
        knots, factors = (
            [network[table][f"{key},{number}"] for number in range(network[size])]
            for table, size in (
                ("knots_dict", "knots_size"),
                ("coefs_dict", "coefs_size"),
            )
        )
        factors = [factor * network["scale_sp_dict"][key] for factor in factors]
        for number, row in enumerate(find_polynomials(knots, factors), start=1):
            pieces[name, f"piece-{number}"] = row
    return Data(
        inputs=inputs,
        bias=pd.Series(bias),
        activations=pd.DataFrame.from_dict(
            activations, orient="index", columns=["start", "end", "base"]
        ),
        pieces=pd.DataFrame(
            list(pieces.values()),
            index=pd.MultiIndex.from_tuples(pieces),
            columns=["start", "length", "c0", "c1", "c2", "c3"],
        ),
        mean=network["mean_output_dict"]["0"],
        deviation=network["std_output_dict"]["0"],
    )


def find_polynomials(knots: list[float], factors: list[float]) -> np.ndarray:
    """Return the start, length and coefficients of a cubic spline in each piece.

    Four points of a piece determine its polynomial.
    """
    t = np.array(knots)
    start, length = t[:-1], np.diff(t)
    shares = np.array([0, 1 / 3, 2 / 3, 1])
    x = start[:, None] + length[:, None] * shares
    # The usual recursion for the basis functions of a spline (Cox and de Boor). A
    # function of degree 0 is 1 in its own piece. The rows are the pieces.
    basis = [np.full(4, 1.0) * (start == own)[:, None] for own in start]
    for degree in (1, 2, 3):
        basis = [
            (x - t[n]) / (t[n + degree] - t[n]) * basis[n]
            + (t[n + degree + 1] - x) / (t[n + degree + 1] - t[n + 1]) * basis[n + 1]
            for n in range(len(basis) - 1)
        ]
    values = sum(factor * part for factor, part in zip(factors, basis, strict=True))
    coefficients = np.linalg.solve(np.vander(shares, increasing=True), values.T).T
    return np.column_stack([start, length, coefficients])


if __name__ == "__main__":
    # Read every instance once, to check that the parser handles all of them.
    for name in names(HERE):
        data = load(name)
        print(name, len(data.inputs), len(data.activations), len(data.pieces))
