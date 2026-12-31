import math

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.coil_spring_design.data_loader import Data, load
from minlplib.coil_spring_design.gamspy_model import build_model

SOURCE = "MINLPLib, instance spring, https://www.minlplib.org/spring.html"


def best_volume(data: Data) -> float:
    """Try every wire and number of coils.

    With both given, a narrower spring needs less wire. It must be wide enough for the
    stroke, and all other constraints only limit its width from above.
    """
    volumes = []
    for wire in data.wires:
        for coils in range(1, data.max_coils + 1):
            give = data.stroke / (data.max_load - data.preload)
            coil = (give * data.shear_modulus * wire**4 / (8 * coils)) ** (1 / 3)
            length = data.max_load * give + 1.05 * (coils + 2) * wire
            if length > data.max_length:
                continue
            # For springs that are less than 1.87 times as wide as their wire is thick,
            # the stress would fall with the width. No spring that fits is that narrow.
            index = coil / wire
            assert index > 1.87
            assert coil >= 2 * min(data.wires)
            wahl = (4 * index - 1) / (4 * index - 4) + 0.615 / index
            stress = 8 * data.max_load * coil * wahl / (math.pi * wire**3)
            if stress <= data.max_stress and coil + wire <= data.max_diameter:
                volumes.append((math.pi * wire) ** 2 / 4 * coil * (coils + 2))
    return min(volumes)


def test_coil_spring_design():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalLocal)

    # The volume in the instance lacks a factor of pi, as the README explains.
    assert Published(0.8462441005 * math.pi, SOURCE).matches(model.objective_value)
    assert model.objective_value == pytest.approx(best_volume(data), rel=1e-4)
