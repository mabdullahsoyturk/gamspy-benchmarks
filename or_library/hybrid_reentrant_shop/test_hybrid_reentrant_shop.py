from itertools import product

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from or_library.hybrid_reentrant_shop.data_loader import Data, files, load, load_file
from or_library.hybrid_reentrant_shop.gamspy_model import build_model, get_batches

OWN_SOLVE = "solved to optimality with CPLEX"
PAPER = "Chakhlevitch and Glass, Table 2, https://openaccess.city.ac.uk/id/eprint/2374/"


def find_makespan(data: Data, batches: list[list[int]]) -> int:
    """Calculate when all jobs are finished, without GAMSPy."""
    setup = data.jobs.set_index("job")["setup"].to_dict()
    processing = data.jobs.set_index("job")["processing"].to_dict()
    machine, other = 0, 0  # when the two machines are free
    server = 0  # when the server is free
    initialized = 0  # when the last job was initialized
    for batch in batches:
        machine, other = other, machine
        server_can_start = {}
        initialized = max(initialized, machine)
        for job in batch:
            initialized += data.initialization
            server_can_start[job] = initialized
        machine = initialized
        for job in batch:
            server = max(server, server_can_start[job]) + setup[job]
            machine = max(machine, server) + processing[job]
    return max(machine, other)


def try_all_batches(data: Data) -> int:
    """Return the shortest makespan of all ways to split the jobs into batches."""
    best = []
    for starts in product([False, True], repeat=len(data.jobs) - 1):
        batches = [[1]]
        for job, starts_batch in enumerate(starts, start=2):
            if starts_batch:
                batches.append([])
            batches[-1].append(job)
        best.append(find_makespan(data, batches))
    return min(best)


def use_first_free_machine(data: Data) -> int:
    """Return the makespan if each job goes to the first free machine, one by one."""
    free = [0, 0]
    server = 0
    for _, setup, processing in data.jobs.itertuples(index=False):
        machine = 1 if free[0] > free[1] else 0
        server = max(server, free[machine] + data.initialization) + setup
        free[machine] = server + processing
    return max(free)


def solve(data: Data) -> gp.Model:
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def test_parser():
    assert len(files()) == 27
    data = load("hrs-10_1-1")
    assert data.initialization == 1
    assert data.jobs["setup"].tolist() == [15, 21, 31, 15, 32, 8, 11, 32, 19, 16]
    assert data.jobs["processing"].tolist() == [43, 30, 34, 43, 45, 32, 59, 42, 20, 42]


@pytest.mark.parametrize("name", ["hrs", "hrs-10_1", "hrs-10_1-x", "hrs-11_1-1"])
def test_unknown_instance(name):
    with pytest.raises(ValueError, match="hrs-10_1-5"):
        load(name)


@pytest.mark.parametrize("name", ["hrs-10_1-0", "hrs-10_1-51"])
def test_unknown_number(name):
    with pytest.raises(ValueError, match="hrs-10_1-1 to hrs-10_1-50"):
        load(name)


@pytest.mark.parametrize(
    ("file", "average"),
    [("hrs-10_025", 12.03), ("hrs-10_1", 29.00), ("hrs-10_25", 8.56)],
)
def test_published_averages(file, average):
    # The paper only publishes averages: by how many percent the schedules without
    # batches are longer than the optimal ones. This checks that we read the rules of
    # the problem in the same way.
    longer = [
        100 * (use_first_free_machine(data) / try_all_batches(data) - 1)
        for data in load_file(file)
    ]
    assert len(longer) == 50
    assert Published(average, PAPER).matches(round(sum(longer) / 50, 2))


@pytest.mark.parametrize("name", ["hrs-10_025-2", "hrs-10_1-3", "hrs-10_25-4"])
def test_against_all_batches(name):
    data = load(name)
    assert solve(data).objective_value == pytest.approx(try_all_batches(data))


def test_small_example_against_all_batches():
    # In the instances we solve, the makespan stays the same if the machines don't wait
    # until a batch is initialized. Here it doesn't.
    setup, processing = [2, 4, 4, 1, 4, 3], [6, 10, 5, 2, 9, 9]
    jobs = pd.DataFrame({"job": range(1, 7), "setup": setup, "processing": processing})
    data = Data(5, jobs)
    assert try_all_batches(data) == 43
    assert solve(data).objective_value == pytest.approx(43)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("hrs-10_025-1", 844),
        ("hrs-10_1-1", 256),
        ("hrs-10_25-1", 307),
        ("hrs-25_05-1", 1032),
        ("hrs-25_1-1", 657),
        ("hrs-25_2-1", 561),
        ("hrs-50_1-1", 1108),
        ("hrs-50_2-1", 907),
    ],
)
def test_hybrid_reentrant_shop(name, value):
    data = load(name)
    model = solve(data)
    reference = Proven(value, OWN_SOLVE, integer=True)
    assert reference.matches(model.objective_value)

    batches = get_batches(model)
    assert [job for batch in batches for job in batch] == data.jobs["job"].tolist()
    assert reference.matches(find_makespan(data, batches))
