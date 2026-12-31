from itertools import permutations

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven
from or_library.flow_shop.data_loader import Data, load, load_file
from or_library.flow_shop.gamspy_model import build_model, get_order

OWN_SOLVE = "solved to optimality with CPLEX"


def find_makespan(data: Data, order: list[int]) -> int:
    """Calculate when all jobs are finished, without GAMSPy."""
    duration = data.durations.set_index(["job", "machine"])["duration"].to_dict()
    free = dict.fromkeys(data.machines, 0)  # when each machine has finished its jobs
    for job in order:
        ready = 0
        for machine in data.machines:
            ready = max(ready, free[machine]) + duration[job, machine]
            free[machine] = ready
    return free[data.machines[-1]]


def solve(data: Data) -> gp.Model:
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def test_parser():
    found = load_file("flowshop1")
    assert len(found) == 31
    data = found["car1"]
    assert (len(data.jobs), len(data.machines)) == (11, 5)
    first_job = data.durations.query("job == 1")["duration"].tolist()
    assert first_job == [375, 12, 142, 245, 412]


def test_unknown_instance():
    with pytest.raises(ValueError, match="car1"):
        load("car9")


@pytest.mark.parametrize("shape", [(5, 3), (3, 12)])
def test_small_example_against_all_orders(shape):
    # With 12 machines and 3 jobs, there are more machines than positions.
    jobs, machines = (list(range(1, count + 1)) for count in shape)
    durations = pd.DataFrame(
        [(j, k, 1 + (7 * j * k + 3 * j * j + k) % 11) for j in jobs for k in machines],
        columns=["job", "machine", "duration"],
    )
    data = Data(jobs, machines, durations)
    best = min(find_makespan(data, list(order)) for order in permutations(jobs))
    assert solve(data).objective_value == pytest.approx(best)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("car1", 7038),
        ("car5", 7720),
        ("car7", 6590),
        ("car8", 8366),
        ("reC01", 1247),
        # The README also has reC07, which takes too long for a pipeline.
    ],
)
def test_flow_shop(name, value):
    data = load(name)
    model = solve(data)
    reference = Proven(value, OWN_SOLVE, integer=True)
    assert reference.matches(model.objective_value)

    order = get_order(model)
    assert sorted(order) == data.jobs
    assert reference.matches(find_makespan(data, order))
