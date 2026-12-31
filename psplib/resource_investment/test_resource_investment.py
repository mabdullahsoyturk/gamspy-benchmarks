import random
from itertools import product

import gamspy as gp
import pytest

from common.reference import Proven, Published
from psplib.resource_investment.data_loader import Data, load, parse
from psplib.resource_investment.gamspy_model import build_model, get_start_times

BOUNDS = "RIP/max library, proven best known solutions, links in the README"
OPEN = "solved with CPLEX and a gap of zero"


def is_on_time(data: Data, start: dict[int, int]) -> bool:
    """Check the time lags, the start of the project and the deadline."""
    return (
        start[0] >= 0
        and min(start.values()) >= start[0]
        and start[data.jobs[-1]] <= data.deadline
        and all(
            start[job] + lag <= start[successor]
            for job, successor, lag in data.lags.itertuples(index=False, name=None)
        )
    )


def find_cost(data: Data, start: dict[int, int]) -> int:
    """Return the cost of the resources that a schedule needs."""
    duration = data.durations.set_index("job")["duration"]
    total = 0
    for resource, cost in data.costs.itertuples(index=False, name=None):
        usage = data.usage[data.usage["resource"] == resource]
        amounts = [(start[j], start[j] + duration[j], a) for j, _, a in usage.values]
        total += cost * max(
            (
                sum(a for begin, end, a in amounts if begin <= time < end)
                for time in range(data.deadline + 1)
            ),
            default=0,
        )
    return total


def solve(data: Data) -> tuple[float, dict[int, int]]:
    model = build_model(data)
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model.objective_value, get_start_times(model)


def make_project(seed: int) -> Data:
    """Make a small project with time lags that a random schedule keeps."""
    rng = random.Random(seed)
    jobs = [1, 2, 3, 4]
    duration = {j: rng.randint(1, 4) for j in jobs}
    start = {j: rng.randint(0, 4) for j in jobs}
    end = max(start[j] + duration[j] for j in jobs)
    links = {0: {j: 0 for j in jobs}, **{j: {5: duration[j]} for j in jobs}, 5: {}}
    for i, j in rng.sample([(i, j) for i in jobs for j in jobs if i != j], 4):
        links[i][j] = start[j] - start[i] - rng.randint(0, 2)
    lines = [f"4 2 0 0 {end + rng.randint(0, 1)}"]
    for job, lags in links.items():
        brackets = [f"[{lag}]" for lag in lags.values()]
        lines.append(" ".join(map(str, [job, 1, len(lags), *lags, *brackets])))
    lines.append("0 1 0 0 0")
    lines += [
        f"{j} 1 {duration[j]} {rng.randint(0, 5)} {rng.randint(0, 5)}" for j in jobs
    ]
    lines += ["5 1 0 0 0", f"{rng.randint(1, 9)} {rng.randint(1, 9)}"]
    return parse("\n".join(lines))


def find_best(data: Data) -> int:
    """Return the lowest cost, without the model, by trying all possible schedules."""
    lags = list(data.lags.itertuples(index=False, name=None))
    duration = dict(data.durations.itertuples(index=False, name=None))
    prices = dict(data.costs.itertuples(index=False, name=None))
    needs = dict(((job, name), a) for job, name, a in data.usage.values)
    best = sum(prices[name] * amount for (_, name), amount in needs.items())

    def get_cost(start: dict[int, int]) -> int:
        """Return the cost of the jobs that have a start time."""
        return sum(
            price
            * max(
                sum(
                    needs.get((job, name), 0)
                    for job, begin in start.items()
                    if begin <= time < begin + duration[job]
                )
                for time in range(data.deadline + 1)
            )
            for name, price in prices.items()
        )

    def add(start: dict[int, int]) -> None:
        nonlocal best
        cost = get_cost(start)
        # More jobs never make a schedule cheaper.
        if cost >= best:
            return
        if len(start) == len(data.jobs):
            best = cost
            return
        job = data.jobs[len(start)]
        for time in range(data.deadline + 1):
            new = {**start, job: time}
            if all(
                new[a] + lag <= new[b] for a, b, lag in lags if {a, b} <= new.keys()
            ):
                add(new)

    add({0: 0})
    return best


def test_example():
    data = load("example")
    value, start = solve(data)
    assert Proven(48, "our own solve", integer=True).matches(value)
    assert is_on_time(data, start)
    assert find_cost(data, start) == 48
    assert find_best(data) == 48


@pytest.mark.download
def test_parser():
    data = load("j10-rip1")
    assert data.jobs == list(range(12))
    assert data.deadline == 19
    assert data.durations["duration"].tolist() == [0, 9, 1, 10, 6, 9, 10, 1, 8, 6, 2, 0]
    assert data.lags.query("`from` == 7").to_numpy().tolist() == [
        [7, 4, -20],
        [7, 11, 1],
    ]
    assert data.usage.query("job == 4").to_numpy().tolist() == [[4, "R1", 2]]
    assert data.costs.to_numpy().tolist() == [["R1", 10]]


def test_contradicting_lags():
    # Job 2 starts at least 3 periods after job 1, and at most 2.
    text = """2 1 0 0 9
        0 1 1 1 [0]
        1 1 1 2 [3]
        2 1 2 1 3 [-2] [1]
        3 1 0
        0 1 0 0
        1 1 1 1
        2 1 1 1
        3 1 0 0
        5"""
    with pytest.raises(ValueError, match="contradict"):
        parse(text)
    data = parse(text.replace("[-2]", "[-3]"))
    assert solve(data)[0] == 5


# Together, these problems catch a model without any one of its rules.
@pytest.mark.parametrize("seed", [0, 1, 6])
def test_random_projects(seed):
    data = make_project(seed)
    times = range(data.deadline + 1)
    schedules = (
        dict(enumerate([0, *middle, data.deadline]))
        for middle in product(times, repeat=4)
    )
    best = min(find_cost(data, start) for start in schedules if is_on_time(data, start))

    value, start = solve(data)
    assert value == pytest.approx(best)
    assert is_on_time(data, start)
    assert find_cost(data, start) == best


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        pytest.param(
            "j10-rip1", Published(100, BOUNDS, integer=True), marks=pytest.mark.download
        ),
        pytest.param(
            "j10-rip22",
            Published(689, BOUNDS, integer=True),
            marks=pytest.mark.download,
        ),
        pytest.param(
            "j10-rip197", Proven(111, OPEN, integer=True), marks=pytest.mark.download
        ),
        pytest.param(
            "j20-rip1", Published(63, BOUNDS, integer=True), marks=pytest.mark.download
        ),
        pytest.param(
            "j20-rip150", Proven(266, OPEN, integer=True), marks=pytest.mark.download
        ),
        pytest.param(
            "j30-rip1", Published(16, BOUNDS, integer=True), marks=pytest.mark.download
        ),
        pytest.param(
            "j30-rip91", Proven(18, OPEN, integer=True), marks=pytest.mark.download
        ),
    ],
)
def test_resource_investment(name, reference):
    data = load(name)
    value, start = solve(data)
    assert reference.matches(value)
    assert is_on_time(data, start)
    assert find_cost(data, start) == reference.value
