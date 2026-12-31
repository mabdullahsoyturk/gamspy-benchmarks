import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from minlplib.radio_link_frequency_assignment.data_loader import load, read_files
from minlplib.radio_link_frequency_assignment.gamspy_model import build_model, solve


def find_lowest(name: str) -> int:
    """Return the lowest cost, without the model, by trying all choices."""
    data = load(name)
    pairs = list(data.choices)
    # An array with one axis for each pair of links has the cost of all combinations.
    frequency = {}
    for axis, both in enumerate(data.choices.values()):
        shape = [1] * len(pairs)
        shape[axis] = len(both)
        for link in both:
            frequency[link] = both[link].to_numpy().reshape(shape)
    total = 0
    for first, second, distance, cost in data.limits.itertuples(index=False):
        near = np.abs(frequency[first] - frequency[second]) <= distance
        total = total + cost * near
    return total.min()


def solve_and_check(name: str, reference: Proven | Published, costs: dict[str, int]):
    data = load(name)
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)

    # Look up the frequencies and check each line of the file with the limits.
    frequency = {}
    for (pair, choice), chosen in model.container["choose"].toDict().items():
        if chosen > 0.5:
            both = data.choices[pair].iloc[int(choice.removeprefix("choice-"))]
            assert not frequency.keys() & set(both.index)
            frequency |= both.to_dict()
    files = read_files(name)
    assert len(frequency) == len(files["var"].splitlines())
    total = 0
    for line in files["ctr"].splitlines():
        first, second, _, sign, distance, number = line.split()
        apart = abs(frequency[first] - frequency[second])
        if sign == "=":
            assert apart == int(distance)
        elif apart <= int(distance):
            total += costs[number]
    assert total == round(model.objective_value)


def test_example():
    reference = Proven(61, "our own solve", integer=True)
    assert find_lowest("example") == reference.value
    solve_and_check("example", reference, {"1": 1000, "2": 60, "3": 9, "4": 1})


@pytest.mark.download
@pytest.mark.full_license
def test_published():
    reference = Published(159, "MINLPLib, celar6-sub0", integer=True)
    costs = {"1": 1000, "2": 100, "3": 10, "4": 1}
    solve_and_check("CELAR6-SUB0", reference, costs)
