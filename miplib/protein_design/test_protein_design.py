from itertools import combinations, product

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.protein_design.data_loader import Data, load
from miplib.protein_design.gamspy_model import build_model, solve


def compute_energy(data: Data, choice: dict[int, int]) -> float:
    """Return the energy of all positions, or infinity if the choices don't fit."""
    energy = sum(data.energy.get((i, a), np.inf) for i, a in choice.items())
    pairs = data.pair_energy.index.droplevel(["a", "b"]).unique()
    return energy + sum(
        data.pair_energy.get((i, choice[i], j, choice[j]), np.inf) for i, j in pairs
    )


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1 + 1e-6
    assert reference.matches(model.objective_value)

    choose = model.container["choose"].records
    chosen = choose[choose["level"] > 0.5].iloc[:, :2].astype(int).to_numpy()
    assert len(chosen) == data.energy.index.unique("i").size
    assert compute_energy(data, dict(chosen.tolist())) == round(model.objective_value)


@pytest.mark.full_license
@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("1PGB.11p.9aa.usingEref_self", 1209),
        ("1HZ5.12p.9aa.usingEref_self", 1473),
        ("2TRX.11p.8aa.usingEref_self", 1747),
    ],
)
def test_protein_design(name: str, value: int):
    check(load(name), Published(value, "MIPLIB 2017", integer=True))


@pytest.mark.parametrize("seed", range(4))
def test_all_choices(seed: int):
    # Four positions with four choices, and some choices that aren't possible
    random = np.random.default_rng(seed)
    energy = {
        (i, a): int(random.integers(1, 30))
        for i, a in product(range(1, 5), range(4))
        if (i, a) != (2, 3)
    }
    pair_energy = {
        (i, a, j, b): int(random.integers(1, 30))
        # In the files, the first position can be the larger one.
        for i, j in [(2, 1), *list(combinations(range(1, 5), 2))[1:]]
        for a, b in product(range(4), repeat=2)
        if (i, a) in energy and (j, b) in energy and random.random() > 0.4
    }
    data = Data(
        pd.Series(energy, name="energy").rename_axis(["i", "a"]),
        pd.Series(pair_energy, name="energy").rename_axis(["i", "a", "j", "b"]),
    )
    best = min(
        compute_energy(data, dict(enumerate(choice, start=1)))
        for choice in product(range(4), repeat=4)
    )
    check(data, Proven(best, "all choices", integer=True))


@pytest.mark.download
def test_data():
    data = load()
    assert len(data.energy) == 539 - 101
    assert len(data.pair_energy) == 132_055 - 50_052
    assert data.energy[8, 0] == data.energy[8, 1] == 32
    assert data.pair_energy[1, 8, 6, 8] == 16
    assert data.pair_energy.max() == 3624
    assert (3, 18, 5, 3) not in data.pair_energy.index
