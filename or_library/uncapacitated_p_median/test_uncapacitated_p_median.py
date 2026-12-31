import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from or_library.uncapacitated_p_median.data_loader import find_shortest_paths, load
from or_library.uncapacitated_p_median.gamspy_model import build_model

OPTIMAL = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/pmedopt.txt"


def test_parser():
    data = load("pmed1")
    assert (data.p, len(data.vertices)) == (5, 100)
    distance = data.distances.set_index(["customer", "median"])["distance"]
    assert len(distance) == 100 * 100
    assert (distance[1, 1], distance[1, 2], distance[2, 1]) == (0, 30, 30)


def test_shortest_paths():
    far = np.inf
    lengths = np.array([[0, 5, 1, far], [5, 0, 2, 9], [1, 2, 0, far], [far, 9, far, 0]])
    # The way from the first to the second vertex is shorter through the third one.
    assert find_shortest_paths(lengths).tolist() == [
        [0, 3, 1, 12],
        [3, 0, 2, 9],
        [1, 2, 0, 11],
        [12, 9, 11, 0],
    ]


@pytest.mark.full_license
@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("pmed1", 5819),
        pytest.param("pmed5", 1355, marks=pytest.mark.download),
        pytest.param("pmed10", 1255, marks=pytest.mark.download),
        pytest.param("pmed40", 5128, marks=pytest.mark.download),
    ],
)
def test_uncapacitated_p_median(name, value):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(value, OPTIMAL, integer=True)
    assert reference.matches(model.objective_value)

    # Each vertex goes to the closest median. So the medians are enough to calculate the
    # total distance.
    median = model.container["median"].toDict()
    chosen = [int(j) for j, level in median.items() if level > 0.5]
    assert len(chosen) == data.p
    distances = data.distances[data.distances["median"].isin(chosen)]
    assert reference.matches(distances.groupby("customer")["distance"].min().sum())
