import math

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from minlplib.blood_pressure_groups.data_loader import Data, load
from minlplib.blood_pressure_groups.gamspy_model import (
    STARTS,
    build_model,
    choose_starts,
    solve,
)

REFERENCE = Published(-1138.410564, "MINLPLib, like, point 1, with the sign changed")
NAMES = ["group-1", "group-2", "group-3"]


def test_blood_pressure_groups():
    data = load()
    model = solve(data, choose_starts(data, STARTS))

    # The best solution is a little better than the published one.
    assert model.objective_value == pytest.approx(-1138.3549, abs=1e-3)
    assert model.objective_value > REFERENCE.value
    assert model.objective_value == pytest.approx(_likelihood(data, model))


def test_published_solution():
    data = load()
    start = pd.DataFrame(
        {"share": 1 / 3, "mean": [130, 160, 190], "deviation": 15}, index=NAMES
    )
    model = build_model(data, start)
    model.solve()
    assert model.status in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    assert REFERENCE.matches(model.objective_value)


def test_narrow_groups():
    # With the limit of the source, it is better to put two groups on a single pressure
    # each, which says nothing about the people.
    data = load(smallest_deviation=0.1)
    start = pd.DataFrame(
        {
            "share": [0.1, 0.1, 0.8],
            "mean": [140, 160, 165],
            "deviation": [0.1, 0.1, 35],
        },
        index=NAMES,
    )
    model = build_model(data, start)
    model.solve()
    assert model.objective_value == pytest.approx(-1057.978, abs=1e-2)


def _likelihood(data: Data, model: gp.Model) -> float:
    share, mean, deviation = (
        model.container[name].toDict() for name in ("share", "mean", "deviation")
    )
    total = 0.0
    for pressure, people in data.people.items():
        density = sum(
            share[name]
            * math.exp(-(((pressure - mean[name]) / deviation[name]) ** 2) / 2)
            / (deviation[name] * math.sqrt(2 * math.pi))
            for name in NAMES
        )
        total += people * math.log(density)
    return total
