import json
from pathlib import Path

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.instances import locate
from common.reference import Published
from minlplib.kolmogorov_arnold_network.data_loader import load
from minlplib.kolmogorov_arnold_network.gamspy_model import build_model, solve


def compute_output(name: str, inputs: list[np.ndarray]) -> np.ndarray:
    """Compute the network from its file, with the splines of Cox and de Boor."""
    network = json.loads(locate(Path(__file__).parent, name).read_text())

    def get(table: str, *key: int) -> float:
        return network[table][",".join(map(str, key))]

    def compute_spline(x: np.ndarray, key: tuple[int, int, int]) -> np.ndarray:
        t = [get("knots_dict", *key, n) for n in range(network["knots_size"])]

        def basis(n: int, degree: int) -> np.ndarray:
            if degree == 0:
                return ((t[n] <= x) & (x < t[n + 1])).astype(float)
            left = (x - t[n]) / (t[n + degree] - t[n])
            right = (t[n + degree + 1] - x) / (t[n + degree + 1] - t[n + 1])
            return left * basis(n, degree - 1) + right * basis(n + 1, degree - 1)

        return sum(
            get("coefs_dict", *key, n) * basis(n, 3)
            for n in range(network["coefs_size"])
        )

    values = [
        (x - get("mean_input_dict", n)) / get("std_input_dict", n)
        for n, x in enumerate(inputs)
    ]
    for layer, count in enumerate(network["width"][1:]):
        following = []
        for end in range(count):
            total = get("biases_dict", layer, end)
            for start, x in enumerate(values):
                key = layer, end, start
                total = total + get("scale_base_dict", *key) * x / (1 + np.exp(-x))
                total = total + get("scale_sp_dict", *key) * compute_spline(x, key)
            following.append(total)
        values = following
    return get("mean_output_dict", 0) + get("std_output_dict", 0) * values[0]


def solve_and_check(name: str, starts: int) -> tuple[float, pd.Series]:
    data = load(name)
    model = build_model(data)
    inputs = solve(model, data, starts)
    assert model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.Integer)
    assert (inputs >= data.inputs["least"] - 1e-6).all()
    assert (inputs <= data.inputs["most"] + 1e-6).all()
    # The network gives the same output for these inputs.
    [output] = compute_output(name, [np.array([value]) for value in inputs])
    assert output == pytest.approx(model.objective_value, abs=1e-5)
    return output, inputs


def test_smallest_output():
    """Compare with the outputs for all inputs of a fine grid."""
    name = "Peaks_H1_N2_G3"
    output, inputs = solve_and_check(name, starts=10)
    assert Published(-3.72429999, "MINLPLib, kan_peaks_h1_n2_g3").matches(output)
    grid = np.linspace(-3, 3, 601)
    outputs = compute_output(name, np.meshgrid(grid, grid, indexing="ij"))
    assert outputs.min() - 1e-3 < output <= outputs.min()
    row, column = np.unravel_index(outputs.argmin(), outputs.shape)
    assert inputs.to_numpy() == pytest.approx([grid[row], grid[column]], abs=0.01)


@pytest.mark.full_license
def test_large_network():
    """MINLPLib lists 0.360621 for kan_r5_h1_n8, which isn't the smallest output."""
    output, _ = solve_and_check("R5_H1_N8", starts=2)
    assert output == pytest.approx(0.069328, abs=1e-5)


@pytest.mark.global_solver
def test_global_solver():
    model = build_model(load("Peaks_H1_N2_G3"))
    model.solve(solver="BARON", options=gp.Options(relative_optimality_gap=1e-5))
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_value == pytest.approx(-3.724438, abs=1e-4)
