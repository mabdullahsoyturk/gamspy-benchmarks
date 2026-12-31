from itertools import chain, combinations, pairwise, permutations

import gamspy as gp
import numpy as np
import pytest

from common import instances
from common.reference import Proven, Published
from tsplib.capacitated_vehicle_routing.data_loader import (
    HERE,
    Data,
    load,
    make_data,
    read_tsplib,
)
from tsplib.capacitated_vehicle_routing.gamspy_model import build_model, get_routes

BENCHMARK = "Uchoa et al. (2017), Table 1, https://doi.org/10.1016/j.ejor.2016.08.012"


def to_matrix(data: Data) -> np.ndarray:
    matrix = np.zeros((len(data.demand), len(data.demand)))
    first, second, distance = data.distance.to_numpy().T
    matrix[first.astype(int), second.astype(int)] = distance
    return matrix + matrix.T


def get_length(matrix: np.ndarray, route: tuple[int, ...] | list[int]) -> float:
    return sum(matrix[a, b] for a, b in pairwise([0, *route, 0]))


def check_routes(data: Data, routes: list[list[int]]) -> float:
    """Check the routes with the data only, and return their length."""
    demand = data.demand["demand"].to_numpy()
    assert sorted(chain(*routes)) == list(range(1, len(demand)))
    if data.vehicles is not None:
        assert len(routes) <= data.vehicles
    lengths = [get_length(to_matrix(data), route) for route in routes]
    for route, length in zip(routes, lengths, strict=True):
        assert demand[route].sum() <= data.capacity
        if data.max_time is not None:
            assert length + data.drop_time * len(route) <= data.max_time + 1e-6
    return sum(lengths)


def find_shortest(data: Data) -> float:
    """Return the shortest length, without the model: try all sets of customers."""
    matrix, demand = to_matrix(data), data.demand["demand"].to_numpy()
    n = len(demand)
    limit = np.inf if data.max_time is None else data.max_time
    lengths = {}
    for size in range(1, n):
        for group in combinations(range(1, n), size):
            if demand[list(group)].sum() > data.capacity:
                continue
            length = min(get_length(matrix, route) for route in permutations(group))
            if length + data.drop_time * size <= limit:
                lengths[frozenset(group)] = length

    # The first customer that is left is always in the next route.
    def split(left: frozenset, vehicles: int) -> float:
        if not left:
            return 0
        if vehicles == 0:
            return np.inf
        return min(
            (
                length + split(left - group, vehicles - 1)
                for group, length in lengths.items()
                if group <= left and min(left) in group
            ),
            default=np.inf,
        )

    return split(frozenset(range(1, n)), data.vehicles or n - 1)


def make_random(seed: int, with_time: bool) -> Data:
    random = np.random.default_rng(seed)
    points = random.integers(0, 50, (7, 2))
    distance = np.hypot(*(c[:, None] - c[None, :] for c in points.T))
    demand = np.array([0, *random.integers(1, 10, 6)])
    if not with_time:
        return make_data(demand, distance, 15, int(np.ceil(demand.sum() / 15)))
    drop_time = 10
    # Every customer can be reached, but often not many of them on the same route.
    limit = 2 * distance[0].max() + drop_time * random.uniform(1, 4)
    return make_data(demand, distance, 25, None, limit, drop_time)


def solve(model: gp.Model) -> float:
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value


def test_example():
    data = load("example")
    assert (data.capacity, data.vehicles) == (25, 4)
    assert data.demand.to_numpy()[[0, 1, 10]].tolist() == [[0, 0], [1, 9], [10, 7]]
    # The depot is at (50, 50), and the first customer is at (12, 26).
    assert data.distance.iloc[0].tolist() == [0, 1, 45]
    model = build_model(data)
    reference = Proven(369, "our own solve", integer=True)
    assert reference.matches(solve(model))
    assert reference.matches(check_routes(data, get_routes(model)))
    assert reference.matches(find_shortest(data))


@pytest.mark.download
def test_tsplib_parser():
    data = load("eil22")
    assert data.capacity == 6000
    assert data.vehicles == 4
    assert data.max_time is None
    assert data.demand.to_numpy()[[0, 1, 21]].tolist() == [[0, 0], [1, 1100], [21, 700]]
    # The depot is at (145, 215), and the first customer is at (151, 264).
    assert data.distance.iloc[0].tolist() == [0, 1, 49]


@pytest.mark.download
def test_or_library_parser():
    data = load("vrpnc6")
    assert (data.capacity, data.vehicles) == (160, None)
    assert (data.max_time, data.drop_time) == (200, 10)
    assert data.demand.to_numpy()[[0, 1]].tolist() == [[0, 0], [1, 7]]
    # The depot is at (30, 40), and the first customer is at (37, 52).
    assert data.distance.iloc[0].tolist() == pytest.approx([0, 1, 193**0.5])
    assert load("vrpnc1").max_time is None


# Together, these problems catch a model without any one of its rules.
@pytest.mark.parametrize("with_time", [False, True])
@pytest.mark.parametrize("seed", [0, 1, 2, 3, 12])
def test_random_problems(seed, with_time):
    data = make_random(seed, with_time)
    shortest = find_shortest(data)
    assert np.isfinite(shortest)
    model = build_model(data)
    assert solve(model) == pytest.approx(shortest)
    assert check_routes(data, get_routes(model)) == pytest.approx(shortest)


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        pytest.param(
            "eil22", Published(375, BENCHMARK, integer=True), marks=pytest.mark.download
        ),
        pytest.param(
            "eil23", Published(569, BENCHMARK, integer=True), marks=pytest.mark.download
        ),
        pytest.param(
            "eil33", Published(835, BENCHMARK, integer=True), marks=pytest.mark.download
        ),
        pytest.param(
            "eil7",
            Proven(114, "Solved with CPLEX", integer=True),
            marks=pytest.mark.download,
        ),
        pytest.param(
            "eil31", Published(379, BENCHMARK, integer=True), marks=pytest.mark.download
        ),
        # The published value is 247. See the last test for the reason.
        pytest.param(
            "eil13",
            Proven(290, "Solved with CPLEX", integer=True),
            marks=pytest.mark.download,
        ),
    ],
)
def test_references(name, reference):
    data = load(name)
    model = build_model(data)
    assert reference.matches(solve(model))
    assert check_routes(data, get_routes(model)) == pytest.approx(model.objective_value)


@pytest.mark.download
def test_mixed_up_distances(tmp_path):
    # The published value for eil13 needs a wrong order of the distances.
    text = instances.locate(HERE, "eil13").read_text()
    assert "LOWER_COL" in text
    path = tmp_path / "wrong.vrp"
    path.write_text(text.replace("LOWER_COL", "LOWER_ROW"))
    published = Published(247, BENCHMARK, integer=True)
    assert published.matches(solve(build_model(read_tsplib(path))))
