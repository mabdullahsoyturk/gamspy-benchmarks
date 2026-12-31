from itertools import combinations

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.balanced_groups.data_loader import Data, load
from miplib.balanced_groups.gamspy_model import build_model, get_groups, solve


def count_overlap(people: pd.DataFrame) -> int:
    """Count the equal values of all pairs in a group, once for each person."""
    return 2 * sum(
        sum(x == y for x, y in zip(one, two, strict=True))
        for one, two in combinations(people.itertuples(index=False), 2)
    )


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 2
    assert reference.matches(model.objective_value)

    groups = get_groups(model, data)
    sizes = groups.value_counts()
    assert set(sizes.index) == set(range(1, data.groups + 1))
    assert sizes.max() - sizes.min() <= 1
    overlap = sum(count_overlap(people) for _, people in data.people.groupby(groups))
    assert overlap == reference.value


@pytest.mark.parametrize(
    ("name", "overlap"), [("assign1-5-8", 212), ("assign1-10-4", 422)]
)
def test_balanced_groups(name: str, overlap: int):
    check(load(name), Published(overlap, f"MIPLIB 2017, {name}", integer=True))


def compute_overlap(data: Data, sizes: list[int]) -> int:
    """Try all groups, and return the smallest overlap."""

    def fill(people: frozenset[int], sizes: list[int]) -> int:
        if not sizes:
            return 0
        return min(
            count_overlap(data.people.loc[list(group)])
            + fill(people - set(group), sizes[1:])
            for group in combinations(sorted(people), sizes[0])
        )

    return fill(frozenset(data.people.index), sizes)


@pytest.mark.parametrize(
    ("name", "sizes"), [("assign1-3-26", [3, 3, 2]), ("assign1-2-23", [5, 4])]
)
def test_all_groups(name: str, sizes: list[int]):
    data = load(name)
    assert len(data.people) == sum(sizes)
    overlap = compute_overlap(data, sizes)
    check(data, Proven(overlap, "all groups", integer=True))
