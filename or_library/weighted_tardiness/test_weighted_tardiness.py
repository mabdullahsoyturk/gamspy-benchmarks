from itertools import permutations

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from or_library.weighted_tardiness.data_loader import load, load_file
from or_library.weighted_tardiness.gamspy_model import build_model, get_order

FILES = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/"


def find_tardiness(data: pd.DataFrame, order: list[int]) -> int:
    """Calculate the total weighted tardiness of an order, without GAMSPy."""
    jobs = data.set_index("job")
    end = 0
    total = 0
    for job in order:
        end += int(jobs["time"][job])
        total += int(jobs["weight"][job]) * max(end - int(jobs["due"][job]), 0)
    return total


def solve(data: pd.DataFrame) -> gp.Model:
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def test_parser():
    problems = load_file("wt40")
    assert len(problems) == 125
    first = problems[0]
    assert first["time"].tolist()[:3] == [26, 24, 79]
    assert first["weight"].tolist()[:3] == [1, 10, 9]
    assert len(first) == 40


@pytest.mark.parametrize("name", ["wt40", "wt40-0", "wt40-126", "wt40-x"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="wt40-1 to wt40-125"):
        load(name)


@pytest.mark.parametrize("seed", range(6))
def test_small_example_against_all_orders(seed):
    jobs = range(1, 7)
    data = pd.DataFrame(
        {
            "job": jobs,
            "time": [1 + (5 * j + 3 * seed * j) % 8 for j in jobs],
            "weight": [1 + (3 * j * j + seed) % 5 for j in jobs],
            "due": [2 + (7 * j + 5 * seed) % 17 for j in jobs],
        }
    )
    best = min(find_tardiness(data, list(order)) for order in permutations(jobs))
    model = solve(data)
    assert model.objective_value == pytest.approx(best)
    assert find_tardiness(data, get_order(model)) == best


def test_identical_jobs():
    data = pd.DataFrame(
        {"job": [1, 2, 3], "time": [2, 2, 2], "weight": [3, 3, 3], "due": [1, 1, 1]}
    )
    assert solve(data).objective_value == pytest.approx(3 * (1 + 3 + 5))


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("wt40-27", 64),
        ("wt40-28", 15),
        ("wt40-30", 98),
        ("wt40-51", 0),
        pytest.param(
            "wt50-26", 2, marks=[pytest.mark.download, pytest.mark.full_license]
        ),
    ],
)
def test_weighted_tardiness(name, value):
    data = load(name)
    model = solve(data)
    file = name.split("-")[0].replace("wt", "wtopt")
    reference = Published(value, f"{FILES}{file}.txt", integer=True)
    assert reference.matches(model.objective_value)

    order = get_order(model)
    assert sorted(order) == data["job"].tolist()
    assert reference.matches(find_tardiness(data, order))
