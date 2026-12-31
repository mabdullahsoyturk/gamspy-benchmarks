from math import log

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.phase_equilibrium.data_loader import Data, load
from minlplib.phase_equilibrium.gamspy_model import build_model, solve

ENERGIES = {"ex6_1_1": -0.02019831, "ex6_1_3": -0.3524978}


def get_energy(data: Data, moles: dict[str, float]) -> float:
    """Free energy of one phase, from the NRTL equation."""
    total = sum(moles.values())
    energy = 0
    for i, amount in moles.items():
        above = sum(
            data.tau.loc[j, i] * data.interaction.loc[j, i] * moles[j] for j in moles
        )
        below = sum(data.interaction.loc[j, i] * moles[j] for j in moles)
        energy += amount * (log(amount / total) + above / below)
    return energy


@pytest.mark.parametrize(("name", "reference"), ENERGIES.items())
def test_phase_equilibrium(name: str, reference: float):
    data = load(name)
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, abs=2e-8)

    amounts = model.container["x"].toDict()
    layers = [
        {i: amounts[i, layer] for i in data.amount.index}
        for layer in ("layer-1", "layer-2")
    ]
    for component, amount in data.amount.items():
        assert sum(layer[component] for layer in layers) == pytest.approx(amount)
        assert min(layer[component] for layer in layers) > 0
    energy = sum(get_energy(data, layer) for layer in layers)
    assert energy == pytest.approx(model.objective_value, abs=1e-8)
    # The split makes the energy lower.
    assert energy < get_energy(data, data.amount.to_dict()) - 1e-3
