from itertools import combinations, product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Published
from or_library.aircraft_landing.data_loader import Data, load
from or_library.aircraft_landing.gamspy_model import build_model, get_landings

SOURCE = "https://arxiv.org/abs/1311.2880, Tables 1 and 2"


def is_valid(data: Data, landings: dict[int, tuple[int, float]]) -> bool:
    """Check without GAMSPy the runways, the landing times and the separations."""
    if set(landings) != set(data.planes["plane"]):
        return False
    for plane in data.planes.itertuples():
        runway, time = landings[plane.plane]
        if not 1 <= runway <= data.runways:
            return False
        if not plane.earliest - 1e-4 <= time <= plane.latest + 1e-4:
            return False
    separation = data.separations.set_index(["first", "second"])["separation"].to_dict()
    for i, j in combinations(landings, 2):
        if landings[i][0] == landings[j][0]:
            gap = landings[j][1] - landings[i][1]
            i_first = gap >= separation[i, j] - 1e-4
            j_first = -gap >= separation[j, i] - 1e-4
            if not i_first and not j_first:
                return False
    return True


def find_cost(data: Data, landings: dict[int, tuple[int, float]]) -> float:
    cost = 0
    for plane in data.planes.itertuples():
        time = landings[plane.plane][1]
        cost += plane.early_penalty * max(plane.target - time, 0)
        cost += plane.late_penalty * max(time - plane.target, 0)
    return cost


def solve(data: Data) -> gp.Model:
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def test_parser():
    data = load("airland1-1")
    assert len(data.planes) == 10
    assert data.planes.iloc[0].tolist() == [1, 129, 155, 559, 10, 10]
    separation = data.separations.set_index(["first", "second"])["separation"]
    assert len(separation) == 10 * 9
    assert (separation[1, 2], separation[3, 4]) == (3, 8)


@pytest.mark.parametrize("name", ["airland1", "airland1-0", "airland1-x"])
def test_unknown_number_of_runways(name):
    with pytest.raises(ValueError, match="number of runways"):
        load(name)


@pytest.mark.parametrize("runways", [1, 2])
def test_small_example_against_all_landings(runways):
    planes = pd.DataFrame(
        [(1, 5, 8, 10, 2, 5), (2, 6, 8, 8, 1, 1), (3, 5, 8, 13, 2, 4)],
        columns=[
            "plane",
            "earliest",
            "target",
            "latest",
            "early_penalty",
            "late_penalty",
        ],
    )
    separations = pd.DataFrame(
        [(1, 2, 1), (1, 3, 5), (2, 1, 3), (2, 3, 4), (3, 1, 2), (3, 2, 6)],
        columns=["first", "second", "separation"],
    )
    data = Data(runways, planes, separations)
    # All numbers are integers, so there is an optimal solution with integer times.
    choices = [
        product(range(1, runways + 1), range(plane.earliest, plane.latest + 1))
        for plane in planes.itertuples()
    ]
    plans = [dict(enumerate(plan, start=1)) for plan in product(*choices)]
    best = min(find_cost(data, plan) for plan in plans if is_valid(data, plan))
    model = solve(data)
    assert model.objective_value == pytest.approx(best)
    assert is_valid(data, get_landings(model))


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("airland1-1", 700),
        ("airland1-2", 90),
        *(
            pytest.param(name, value, marks=pytest.mark.download)
            for name, value in [
                ("airland2-1", 1480),
                ("airland3-1", 820),
                ("airland4-1", 2520),
                ("airland4-3", 130),
            ]
        ),
        *(
            pytest.param(
                name, value, marks=[pytest.mark.download, pytest.mark.full_license]
            )
            for name, value in [
                ("airland6-1", 24442),
                ("airland8-1", 1950),
                # The first file where the early and late penalties differ
                ("airland9-3", 75.75),
            ]
        ),
    ],
)
def test_aircraft_landing(name, value):
    data = load(name)
    model = solve(data)
    reference = Published(value, SOURCE)
    assert reference.matches(model.objective_value)
    landings = get_landings(model)
    assert is_valid(data, landings)
    assert reference.matches(find_cost(data, landings))
