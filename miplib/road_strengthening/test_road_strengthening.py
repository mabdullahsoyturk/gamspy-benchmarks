from dataclasses import replace
from itertools import product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.road_strengthening.data_loader import Data, load
from miplib.road_strengthening.gamspy_model import (
    build_model,
    find_paths,
    make_diagram,
    solve,
)


def compute_cost(data: Data, chosen: set[int]) -> float:
    """Return the expected travel cost by looking at all cases for the used links."""
    survival = {
        link: 1 if link in chosen else chance
        for link, chance in data.links["survival"].items()
    }
    total = 0
    for pair in data.pairs.values():
        paths = find_paths(data.links, *pair)
        used = sorted(frozenset().union(*(path for path, _ in paths)))
        for answers in product([True, False], repeat=len(used)):
            chance = 1
            for link, survives in zip(used, answers, strict=True):
                chance *= survival[link] if survives else 1 - survival[link]
            if chance > 0:
                intact = {link for link, ok in zip(used, answers, strict=True) if ok}
                lengths = [length for path, length in paths if path <= intact]
                total += chance * min(lengths, default=data.penalty)
    return total


def get_chosen(model: gp.Model, data: Data) -> set[int]:
    level = model.container["strengthen"].toDense()
    return set(data.links.index[level > 0.5])


def check(data: Data, reference: Proven | Published) -> set[int]:
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1e-3
    assert reference.matches(model.objective_value)
    chosen = get_chosen(model, data)
    assert data.links.loc[[*chosen], "cost"].sum() <= data.budget
    return chosen


def test_all_pairs():
    chosen = check(load(), Published(204.08170701, "MIPLIB 2017"))
    assert chosen == {10, 17, 21, 22, 23, 25}


@pytest.mark.parametrize(("pair", "paths"), [("14-20", 14), ("14-7", 30), ("4-8", 12)])
def test_paths(pair: str, paths: int):
    # The numbers of paths are in the paper by Haus et al.
    data = load(pair)
    assert len(find_paths(data.links, *data.pairs[pair])) == paths


def test_data():
    # The paper has 30 links. Only links 1, 2, 15, 19 and 27 are left out.
    links = load().links
    assert set(range(1, 31)) - set(links.index) == {1, 2, 15, 19, 27}
    assert links["cost"].sum() == 10_600
    assert links["length"].sum() == pytest.approx(104.74)


def test_path_lengths():
    # The shortest paths are in the paper by Peeta et al.
    data = load("9-7")
    paths = dict(find_paths(data.links, "9", "7"))
    assert min(paths.values()) == 9.46
    assert paths[frozenset([11, 12, 9])] == 14.85
    assert paths[frozenset([14, 17, 16, 10])] == 16.89
    assert paths[frozenset([11, 6, 7, 9])] == 18.45


# There are three ways from a to d.
SMALL = pd.DataFrame(
    [
        ("a", "b", 1, 3, 0.5),
        ("b", "d", 1, 2, 0.6),
        ("a", "c", 2, 2, 0.7),
        ("c", "d", 2, 3, 0.8),
        ("b", "c", 0.5, 1, 0.9),
    ],
    index=[1, 2, 3, 4, 5],
    columns=["from", "to", "length", "cost", "survival"],
)


@pytest.mark.parametrize("budget", range(0, 12, 2))
def test_all_choices(budget: int):
    data = Data(SMALL, {"a-d": ("a", "d"), "b-c": ("b", "c")}, budget, penalty=20)
    choices = [
        {link for link, take in zip(SMALL.index, takes, strict=True) if take}
        for takes in product([True, False], repeat=5)
    ]
    best = min(
        compute_cost(data, choice)
        for choice in choices
        if SMALL.loc[[*choice], "cost"].sum() <= budget
    )
    chosen = check(data, Proven(best, "all choices"))
    assert compute_cost(data, chosen) == pytest.approx(best)


def test_part_of_istanbul():
    # The model must agree with the simulation for real data, too.
    data = load("9-7")
    data = replace(data, links=data.links.loc[6:17], budget=700)
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    chosen = get_chosen(model, data)
    assert compute_cost(data, chosen) == pytest.approx(model.objective_value, abs=1e-4)
    assert compute_cost(data, set()) > model.objective_value + 1


def test_diagram():
    # Two links in a row, and one direct way that is longer
    paths = ((frozenset([1, 2]), 3.0), (frozenset([3]), 5.0))
    diagram = make_diagram(paths, penalty=9)
    # If link 1 or link 2 breaks, the same question remains.
    assert len(diagram) == 6
    assert sorted(diagram["link"]) == [0, 0, 0, 1, 2, 3]
    assert sorted(diagram["cost"]) == [0, 0, 0, 3, 5, 9]
