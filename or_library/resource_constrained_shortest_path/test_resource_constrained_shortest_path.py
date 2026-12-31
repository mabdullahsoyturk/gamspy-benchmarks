import heapq
from itertools import pairwise

import gamspy as gp
import numpy as np
import pandas as pd
import pytest

from common.reference import Proven
from or_library.resource_constrained_shortest_path.data_loader import Data, load, parse
from or_library.resource_constrained_shortest_path.gamspy_model import (
    build_model,
    get_path,
)

LARGE = [pytest.mark.download, pytest.mark.full_license]


def read_arcs(data: Data) -> dict[tuple[int, int], tuple[int, tuple[int, ...]]]:
    """Return the cost and the needs of each arc."""
    needs: dict[tuple[int, int], list[int]] = {}
    for start, end, _, amount in data.needs.itertuples(index=False):
        needs.setdefault((start, end), []).append(amount)
    return {
        (start, end): (cost, tuple(needs[start, end]))
        for start, end, cost in data.arcs.itertuples(index=False)
    }


def check_path(data: Data, path: list[int]) -> int:
    """Check the path without the model, and return its cost."""
    assert (path[0], path[-1]) == (1, data.nodes)
    assert len(set(path)) == len(path)
    arcs = read_arcs(data)
    used = [arcs[arc] for arc in pairwise(path)]
    totals = [sum(amounts) for amounts in zip(*(n for _, n in used), strict=True)]
    assert all(np.array(totals) <= data.limits["limit"])
    return sum(cost for cost, _ in used)


def find_cheapest(data: Data) -> float:
    """Return the lowest cost with a label algorithm.

    It extends the cheapest path so far, unless another path to the same node costs no
    more and needs no more of any resource.
    """
    limits = data.limits["limit"].tolist()
    following: dict[int, list[tuple[int, int, tuple[int, ...]]]] = {}
    for (start, end), (cost, needs) in read_arcs(data).items():
        following.setdefault(start, []).append((end, cost, needs))
    kept: dict[int, list[tuple[int, ...]]] = {}
    queue = [(0, 1, (0,) * len(limits))]
    while queue:
        total, node, used = heapq.heappop(queue)
        if node == data.nodes:
            return total
        others = kept.setdefault(node, [])
        if any(all(a <= b for a, b in zip(o, used, strict=True)) for o in others):
            continue
        others.append(used)
        for end, cost, needs in following.get(node, []):
            new = tuple(a + b for a, b in zip(used, needs, strict=True))
            if all(a <= b for a, b in zip(new, limits, strict=True)):
                heapq.heappush(queue, (total + cost, end, new))
    return float("inf")


def make_random(seed: int) -> Data:
    """Return a problem with 8 nodes and two resources. It can have circles."""
    random = np.random.default_rng(seed)
    arcs, needs = [], []
    for start in range(1, 9):
        for end in range(1, 9):
            if start != end and random.random() < 0.35:
                arcs.append((start, end, int(random.integers(1, 30))))
                needs += [(start, end, r, int(random.integers(0, 10))) for r in (1, 2)]
    return Data(
        8,
        pd.DataFrame(arcs, columns=["start", "end", "cost"]),
        pd.DataFrame(needs, columns=["start", "end", "resource", "amount"]),
        pd.DataFrame(
            [(1, int(random.integers(8, 18))), (2, int(random.integers(8, 18)))],
            columns=["resource", "limit"],
        ),
    )


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_parser():
    data = load("rcsp1")
    assert (data.nodes, len(data.arcs), len(data.needs)) == (100, 955, 955)
    assert data.limits.to_numpy().tolist() == [[1, 73]]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("2 1 1 0 5 0 0 1 2 7", "header"),
        ("2 1 1 1 5 0 0 1 2 7 3", "Lower limits"),
        ("2 1 1 0 5 0 1 1 2 7 3", "Lower limits"),
        ("2 1 1 0 5 1 0 1 2 7 3", "Lower limits"),
        ("2 1 1 0 5 0 0 1 2 -7 3", "negative"),
        ("2 1 1 0 5 0 0 1 2 7 -3", "negative"),
    ],
)
def test_wrong_file(text, message):
    data = parse("2 1 1 0 5 0 0 1 2 7 3")
    assert data.arcs.to_numpy().tolist() == [[1, 2, 7]]
    assert data.needs.to_numpy().tolist() == [[1, 2, 1, 3]]
    with pytest.raises(ValueError, match=message):
        parse(text)


# In both, one unit more or less of the resources changes the cost.
@pytest.mark.parametrize("seed", [3382, 3525])
def test_random_problems(seed):
    data = make_random(seed)
    model = build_model(data)
    cheapest = find_cheapest(data)
    assert solve(model) == pytest.approx(cheapest)
    assert check_path(data, get_path(model)) == cheapest


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("rcsp1", 131),
        pytest.param("rcsp8", 14, marks=pytest.mark.download),
        pytest.param("rcsp16", 17, marks=pytest.mark.download),
        pytest.param("rcsp21", 858, marks=LARGE),
        pytest.param("rcsp24", 5, marks=LARGE),
    ],
)
def test_proven(name, value):
    data = load(name)
    assert find_cheapest(data) == value
    model = build_model(data)
    reference = Proven(value, "our own solve and a label algorithm", integer=True)
    assert reference.matches(solve(model))
    assert check_path(data, get_path(model)) == value


@pytest.mark.download
@pytest.mark.full_license
def test_no_solution():
    data = load("rcsp14")
    assert find_cheapest(data) == float("inf")
    model = build_model(data)
    model.solve()
    assert model.status in (
        gp.ModelStatus.InfeasibleGlobal,
        gp.ModelStatus.IntegerInfeasible,
    )
