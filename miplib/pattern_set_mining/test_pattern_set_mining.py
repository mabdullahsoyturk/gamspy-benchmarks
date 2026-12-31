from itertools import combinations_with_replacement

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from miplib.pattern_set_mining.data_loader import Data, load, read_examples
from miplib.pattern_set_mining.gamspy_model import build_model, get_patterns, solve


def get_covered(examples: np.ndarray, patterns: list[list[int]]) -> int:
    """Count the examples that have all features of some pattern."""
    return sum(
        any(all(example[i - 1] for i in pattern) for pattern in patterns)
        for example in examples
    )


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation < model.objective_value + 1
    assert reference.matches(model.objective_value)

    patterns = get_patterns(model)
    assert len(patterns) == data.patterns
    positive = get_covered(data.positive, patterns)
    negative = get_covered(data.negative, patterns)
    assert positive - negative == reference.value


def test_default_instance():
    check(load(), Proven(91, "CPLEX", integer=True))


@pytest.mark.download
def test_anneal():
    check(load("anneal-k1"), Proven(494, "CPLEX", integer=True))


@pytest.mark.parametrize(("patterns", "value"), [(1, 17), (2, 21)])
def test_all_patterns(patterns: int, value: int):
    """Compare with all patterns of the first eight features that differ."""
    data = load(patterns=patterns)
    examples = np.vstack([data.positive, data.negative])
    columns = np.flatnonzero(examples.mean(axis=0) > 0.3)[0:16:2]
    small = Data(patterns, data.positive[:40, columns], data.negative[:, columns])

    sets = (np.arange(2**8)[:, None] >> np.arange(8)) & 1 == 1
    # match[s, e] is True if example e has all features of the set s.
    positive, negative = (
        (~sets[:, None, :] | examples[None, :, :]).all(axis=2)
        for examples in (small.positive, small.negative)
    )
    best = max(
        positive[list(chosen)].any(axis=0).sum()
        - negative[list(chosen)].any(axis=0).sum()
        for chosen in combinations_with_replacement(range(len(sets)), patterns)
    )
    assert best == value
    check(small, Proven(int(best), "all patterns", integer=True))


def test_read_examples():
    rows = [{"set": [1, [3, 5]]}, {"set": []}]
    assert read_examples(rows, 6).astype(int).tolist() == [
        [1, 0, 1, 1, 1, 0],
        [0, 0, 0, 0, 0, 0],
    ]
