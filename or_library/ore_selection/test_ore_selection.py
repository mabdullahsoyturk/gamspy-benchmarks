from itertools import product

import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from or_library.ore_selection.data_loader import OPTIONS, Data, load, parse
from or_library.ore_selection.gamspy_model import build_model, get_choices


def get_objectives(data: Data, choices: np.ndarray) -> np.ndarray:
    """Return the objective of each row of choices, without the model.

    A row has the number of the option for each block, in the order of the table.
    """
    grades = data.grades.pivot(index="simulation", columns="block", values="grade")
    recovery = data.options["recovery"].to_numpy()[choices]
    cost = data.options["cost"].to_numpy()[choices].sum(axis=1)
    income = data.price * recovery @ grades.to_numpy().T
    payoff = data.weight * (income - cost[:, None])
    risk = (np.maximum(data.target - payoff, 0) ** 2).mean(axis=1)
    return (payoff.mean(axis=1) - data.risk_factor * risk) / (1 + data.risk_factor)


def get_objective(data: Data, model: gp.Model) -> float:
    """Return the objective of the solution, without the equations of the model."""
    choices = get_choices(model)
    assert sorted(choices) == sorted(data.grades["block"].unique())
    numbers = {option: k for k, option in enumerate(data.options["option"])}
    row = [numbers[choices[block]] for block in sorted(choices)]
    return get_objectives(data, np.array([row]))[0]


def make_random(seed: int) -> Data:
    """Return a problem with 5 blocks and 4 simulations."""
    random = np.random.default_rng(seed)
    # Blocks with similar grades, so that no option is the best one for all of them.
    level = random.uniform(0.2, 1.5, 5)
    grades = np.maximum(level + random.normal(0, 0.8, (4, 5)), 0).round(2)
    target = random.uniform(-80, 200)
    factor = random.choice([0.001, 0.01, 0.1])
    return parse(" ".join(map(str, grades.ravel())), 5, target, factor)


def solve(model: gp.Model) -> float:
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("osp1-0.01")
    assert (data.target, data.risk_factor) == (350_000, 0.01)
    assert len(data.grades) == 100 * 2500
    grades = data.grades.set_index(["simulation", "block"])["grade"]
    values = [2.26, 1.56, 2.26, 13.4]
    assert [grades[1, 1], grades[1, 2], grades[2, 1], grades[100, 2500]] == values


def test_wrong_file():
    data = parse("1 2 3 4 5 6", 3, 10, 0.5)
    assert data.grades.to_numpy().tolist() == [
        *([1, 1, 1], [1, 2, 2], [1, 3, 3]),
        *([2, 1, 4], [2, 2, 5], [2, 3, 6]),
    ]
    with pytest.raises(ValueError, match="grade for every block"):
        parse("1 2 3 4 5", 3, 10, 0.5)


# Together, these problems catch a model without any one of its rules. In the last one,
# fractional choices would be better than whole ones.
@pytest.mark.parametrize("seed", [0, 1, 2, 3, 9])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    choices = np.array(list(product(range(len(OPTIONS)), repeat=5)))
    best = get_objectives(data, choices).max()
    assert solve(model) == pytest.approx(best, abs=1e-3)
    assert get_objective(data, model) == pytest.approx(best, abs=1e-3)


@pytest.mark.full_license
def test_published():
    # This value comes from a heuristic, but it is almost the best one.
    reference = Published(-984_312, "Richmond and Beasley (2004), Table 3")
    data = load("osp1-0.01")
    model = build_model(data)
    assert reference.matches(solve(model))
    assert reference.matches(get_objective(data, model))
