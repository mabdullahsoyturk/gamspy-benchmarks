from itertools import product

import gamspy as gp
import pytest

from common.reference import Proven, Published
from miplib.opinion_control.data_loader import Data, load
from miplib.opinion_control.gamspy_model import MARGIN, build_model, simulate, solve


def count(data: Data, controls: list[float]) -> int:
    lowest, highest = data.target
    final = simulate(data, controls)[-1]
    return sum(lowest - MARGIN / 2 < x < highest + MARGIN / 2 for x in final)


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation < model.objective_value + 1 - 1e-6
    assert reference.matches(model.objective_value)

    m = model.container
    controls = m["control"].toDense()[:-1].tolist()
    assert count(data, controls) == round(model.objective_value)
    opinions = m["opinion"].toDense().T
    for calculated, opinion in zip(simulate(data, controls), opinions, strict=True):
        assert opinion == pytest.approx(calculated, abs=1e-6)


@pytest.mark.parametrize(
    ("rounds", "voters"),
    [
        ("1", 3),
        ("2", 4),
        pytest.param("3", 5, marks=pytest.mark.full_license),
    ],
)
def test_opinion_control(rounds: str, voters: int):
    check(load(rounds), Published(voters, "Hegselmann et al.", integer=True))


@pytest.mark.parametrize(
    ("start", "radius", "target"),
    [
        ([0.1, 0.2, 0.55, 0.9], 0.2, (0.3, 0.45)),
        ([0.05, 0.3, 0.5, 0.75], 0.3, (0.6, 0.9)),
        ([0, 0, 0.35, 0.45, 1], 0.25, (0, 0.2)),
        ([0.2, 0.4, 0.6, 0.8], 0.15, (0.45, 0.55)),
    ],
)
def test_all_controls(start: list[float], radius: float, target: tuple[float, float]):
    data = Data(start, radius, target, rounds=2)
    steps = [step / 80 for step in range(81)]
    best = max(count(data, controls) for controls in product(steps, repeat=2))
    check(data, Proven(best, "all controls on a grid", integer=True))


def test_four_rounds():
    # The proof takes too long for a test, so this only checks the best campaign.
    assert count(load("4"), [0.35, 0.04996, 0.5734375, 0.42538063]) == 6


def test_simulate():
    data = Data([0, 0.5, 0.6], 0.25, (0, 1), 2)
    # The first voter listens to nobody else, and then only to the campaign.
    first, second = simulate(data, [0.8, 0.2])[1:]
    assert first == pytest.approx([0, 0.55, (0.5 + 0.6 + 0.8) / 3])
    assert second == pytest.approx([0.1, *[(0.55 + 1.9 / 3) / 2] * 2])
