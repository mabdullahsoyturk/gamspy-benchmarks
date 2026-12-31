from dataclasses import replace
from math import log

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from minlplib.phase_stability.data_loader import Data, load
from minlplib.phase_stability.gamspy_model import build_model, solve

DISTANCES = {"ex6_1_2": -0.03246375, "ex6_1_4": -0.29454129}


def get_potentials(data: Data, x: dict[str, float]) -> pd.Series:
    """Chemical potentials in a phase with these fractions, from the NRTL equation."""
    g, tau = data.interaction, data.tau
    below = {i: sum(g.loc[j, i] * x[j] for j in x) for i in x}
    mean = {i: sum(tau.loc[j, i] * g.loc[j, i] * x[j] for j in x) / below[i] for i in x}
    return pd.Series(
        {
            i: log(x[i])
            + mean[i]
            + sum(x[j] * g.loc[i, j] / below[j] * (tau.loc[i, j] - mean[j]) for j in x)
            for i in x
        }
    )


@pytest.mark.parametrize(("name", "reference"), DISTANCES.items())
def test_phase_stability(name: str, reference: float):
    data = load(name)
    # The potentials of the source are those of the mixture.
    potentials = get_potentials(data, data.share.to_dict())
    assert potentials.to_list() == pytest.approx(data.potential.to_list(), abs=1e-5)

    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, abs=2e-8)

    x = model.container["x"].toDict()
    assert sum(x.values()) == pytest.approx(1)
    differences = get_potentials(data, x) - data.potential
    distance = sum(x[i] * differences[i] for i in x)
    assert distance == pytest.approx(model.objective_value, abs=1e-8)
    # At a minimum, all components have the same difference.
    assert differences.to_list() == pytest.approx([distance] * len(x), abs=1e-5)


def test_stable_mixture():
    # Water with very little butyl acetate doesn't split.
    data = load("ex6_1_2")
    share = pd.Series({"butyl acetate": 0.001, "water": 0.999})
    potential = get_potentials(data, share.to_dict())
    model = build_model(replace(data, share=share, potential=potential))
    solve(model)
    assert model.objective_value == pytest.approx(0, abs=1e-7)
    x = model.container["x"].toDict()
    assert x["water"] == pytest.approx(0.999, abs=1e-4)
