from itertools import pairwise, permutations

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from tsplib.sequential_ordering.data_loader import convert, load, read_matrix
from tsplib.sequential_ordering.gamspy_model import build_model, get_path

OPTIMAL = (
    "TSPLIB, best known solutions for sequential ordering problems, "
    "https://web.archive.org/web/20230519120122/"
    "http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/SOP.html"
)


def get_length(matrix: np.ndarray, path: list[int]) -> int | None:
    """Return the length of a path, or None if it breaks a rule of the file."""
    # The costs of -1 say that the node of the column is before the node of the row.
    order = [node - 1 for node in path]
    sorted_matrix = matrix[np.ix_(order, order)]
    if (np.triu(sorted_matrix, 1) == -1).any():
        return None
    return sum(int(matrix[i, j]) for i, j in pairwise(order))


def find_shortest(matrix: np.ndarray) -> float:
    """Return the length of the shortest path, without the model.

    shortest[group, last] is the length of the shortest path from the first node through
    a group of other nodes to the last one of them.
    """
    n = len(matrix)
    earlier = [{j for j in range(1, n) if matrix[i, j] == -1} for i in range(n)]
    shortest = {(frozenset(), 0): 0}
    for _ in range(n - 1):
        longer = {}
        for (group, last), length in shortest.items():
            for node in set(range(1, n)) - group:
                if earlier[node] <= group:
                    key = group | {node}, node
                    new = length + int(matrix[last, node])
                    longer[key] = min(longer.get(key, np.inf), new)
        shortest = longer
    return min(shortest.values())


def make_random(seed: int, n: int = 7) -> np.ndarray:
    """Return costs for a problem with a few random rules."""
    random = np.random.default_rng(seed)
    matrix = random.integers(1, 30, (n, n))
    order = [0, *(random.permutation(n - 2) + 1), n - 1]
    for a in range(n):
        for b in range(a + 1, n):
            if a == 0 or b == n - 1 or random.random() < 0.15:
                matrix[order[b], order[a]] = -1
    np.fill_diagonal(matrix, 0)
    return matrix


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_convert():
    # Node 2 must be before node 3, and node 3 must be before node 4.
    matrix = np.array(
        [
            [0, 7, 1, 1, 99],
            [-1, 0, 5, 1, 1],
            [-1, -1, 0, 6, 1],
            [-1, 1, -1, 0, 8],
            [-1, -1, -1, -1, 0],
        ]
    )
    data = convert(matrix)
    pairs = [[i, j] for i in range(1, 6) for j in range(i + 1, 6)]
    assert data.before.to_numpy().tolist() == pairs
    steps = [[1, 2, 7], [2, 3, 5], [3, 4, 6], [4, 5, 8]]
    assert data.steps.to_numpy().tolist() == steps
    matrix[1, 2] = -1
    with pytest.raises(ValueError, match="contradict"):
        convert(matrix)


# Problem 101 needs a binary variable. One of the two is enough: if "go" or "before" has
# whole numbers, the other one has them too. For whole numbers, some of the constraints
# follow from the others, so the next test also checks the linear relaxation.
@pytest.mark.parametrize("seed", [0, 1, 36, 101])
def test_random_problems(seed):
    matrix = make_random(seed)
    n = len(matrix)
    paths = ([1, *middle, n] for middle in permutations(range(2, n)))
    lengths = [get_length(matrix, path) for path in paths]
    shortest = min(length for length in lengths if length is not None)
    data = convert(matrix)
    model = build_model(data)
    assert solve(model) == pytest.approx(shortest)
    path = get_path(model, data)
    assert sorted(path) == data.nodes
    assert get_length(matrix, path) == shortest


def test_linear_relaxation():
    # Every constraint makes this value larger. The rules with three nodes also have a
    # part that is only there for this. Without it, the value is 251.33.
    model = build_model(load("example"))
    model.problem = gp.Problem.RMIP
    model.solve()
    assert model.objective_value == pytest.approx(269.5)


def test_example():
    data = load("example")
    model = build_model(data)
    assert Proven(277, "our own solve", integer=True).matches(solve(model))
    path = get_path(model, data)
    assert sorted(path) == data.nodes
    matrix = read_matrix("example")
    assert get_length(matrix, path) == 277
    assert find_shortest(matrix) == 277


@pytest.mark.parametrize(
    ("name", "value"),
    [
        pytest.param("ESC12", 1675, marks=pytest.mark.download),
        pytest.param("ESC07", 2125, marks=pytest.mark.download),
        pytest.param(
            "ESC25", 1681, marks=[pytest.mark.download, pytest.mark.full_license]
        ),
    ],
)
def test_published(name, value):
    data = load(name)
    model = build_model(data)
    assert Published(value, OPTIMAL, integer=True).matches(solve(model))
    path = get_path(model, data)
    assert sorted(path) == data.nodes
    assert get_length(read_matrix(name), path) == value
