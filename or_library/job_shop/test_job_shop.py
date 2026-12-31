from itertools import pairwise

import gamspy as gp
import pytest

from common.reference import Published
from or_library.job_shop.data_loader import load, load_file
from or_library.job_shop.gamspy_model import build_model, get_schedule

JSPLIB = "https://github.com/tamy0612/JSPLIB, instances.json"


def test_parser():
    found = load_file("jobshop1")
    assert len(found) == 82
    data = found["ft06"]
    assert (len(data.jobs), len(data.machines)) == (6, 6)
    first_job = data.operations.query("job == 1")
    # The file numbers the machines from 0, and the loader from 1.
    assert first_job["machine"].tolist() == [3, 1, 2, 4, 6, 5]
    assert first_job["duration"].tolist() == [1, 3, 6, 7, 3, 6]


def test_unknown_instance():
    with pytest.raises(ValueError, match="ft06"):
        load("ft07")


@pytest.mark.parametrize(
    ("name", "value"), [("ft06", 55), ("la01", 666), ("la05", 593)]
)
def test_job_shop(name, value):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(value, JSPLIB, integer=True)
    assert reference.matches(model.objective_value)

    # Check the schedule against the data, without GAMSPy.
    schedule = get_schedule(model)
    start = {
        (job, machine): time
        for machine, operations in schedule.items()
        for time, job in operations
    }
    rows = data.operations.sort_values(["job", "step"])
    duration = rows.set_index(["job", "machine"])["duration"].to_dict()
    end = {key: start[key] + duration[key] for key in duration}
    assert min(start.values()) >= 0
    for job, steps in rows.groupby("job"):
        for machine, following in pairwise(steps["machine"]):
            assert end[job, machine] <= start[job, following] + 1e-4
    for machine, operations in schedule.items():
        for (_, job), (_, following) in pairwise(operations):
            assert end[job, machine] <= start[following, machine] + 1e-4
    assert reference.matches(max(end.values()))
