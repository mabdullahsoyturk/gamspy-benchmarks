from itertools import combinations, product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.multi_skilled_project.data_loader import Data, load
from miplib.multi_skilled_project.gamspy_model import build_model, get_workers, solve


def is_possible(
    data: Data, starts: dict[str, float], workers: dict[str, list[str]]
) -> bool:
    ends = {task: start + data.duration[task] for task, start in starts.items()}
    enough = all(
        sum(skill in data.skills[worker] for worker in workers[task]) >= number
        for task, need in data.need.iterrows()
        for skill, number in need.items()
    )
    in_order = all(ends[one] <= starts[two] for one, two in data.order)
    one_task = all(
        ends[one] <= starts[two]
        or ends[two] <= starts[one]
        or not set(workers[one]) & set(workers[two])
        for one, two in combinations(starts, 2)
    )
    return enough and in_order and one_task


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value - 1
    assert reference.matches(model.objective_value)

    starts = {i: round(x) for i, x in model.container["start"].toDict().items()}
    assert min(starts.values()) >= 0
    assert max(starts[i] + data.duration[i] for i in starts) == reference.value
    assert is_possible(data, starts, get_workers(model))


def test_default_instance():
    check(load(), Proven(15, "CPLEX", integer=True))


@pytest.mark.download
@pytest.mark.parametrize(("name", "makespan"), [("hard_01", 35), ("hard_03", 30)])
def test_published_values(name: str, makespan: int):
    check(load(name), Published(makespan, "MIPLIB 2017", integer=True))


@pytest.mark.parametrize("skilled", [True, False])
@pytest.mark.parametrize("order", [("a", "d"), ("d", "a"), ("d", "b")])
def test_all_schedules(skilled: bool, order: tuple[str, str]):
    """Compare with all schedules of four tasks and three workers."""
    data = Data(
        duration=pd.Series({"a": 2, "b": 1, "c": 2, "d": 1}),
        need=pd.DataFrame(
            {"x": [1, 1, 0, 2], "y": [0, 1, 1, 0]}, index=["a", "b", "c", "d"]
        ),
        skills={"w1": ["x"], "w2": ["x", "y"], "w3": ["x", "y"] if skilled else ["x"]},
        order=[order],
    )
    names = list(data.duration.index)
    first, second = order
    teams = [team for size in (1, 2) for team in combinations(data.skills, size)]
    choices = [
        [
            team
            for team in teams
            if all(
                sum(skill in data.skills[worker] for worker in team) >= number
                for skill, number in data.need.loc[task].items()
            )
        ]
        for task in names
    ]
    best = min(
        max(start + data.duration[task] for task, start in starts.items())
        for times in product(range(5), repeat=4)
        for starts in [dict(zip(names, times, strict=True))]
        if starts[first] + data.duration[first] <= starts[second]
        and any(
            is_possible(data, starts, dict(zip(names, chosen, strict=True)))
            for chosen in product(*choices)
        )
    )
    check(data, Proven(best, "all schedules", integer=True))
