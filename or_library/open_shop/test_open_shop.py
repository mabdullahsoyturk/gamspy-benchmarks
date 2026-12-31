from itertools import pairwise

import gamspy as gp
import pytest

from common.reference import Published
from or_library.open_shop.data_loader import load, load_file
from or_library.open_shop.gamspy_model import build_model, get_schedule

TAILLARD = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/openshop.txt"
MALAPERT = "Malapert et al. (2012), Table 3, https://doi.org/10.1287/ijoc.1100.0446"


def test_parser():
    problems = load_file("openshop")
    assert len(problems) == 6 * 10
    assert (problems["7x7-1"].lower_bound, problems["7x7-1"].upper_bound) == (435, 438)
    last = problems["20x20-10"]
    assert (last.lower_bound, last.upper_bound) == (1241, 1241)


def test_random_numbers():
    # The file has this example, to check the random numbers. Each row is one job here.
    rows = load("openshop-4x4-1").durations.groupby("job")
    assert rows["duration"].apply(list).tolist() == [
        [54, 34, 61, 2],
        [9, 15, 89, 70],
        [38, 19, 28, 87],
        [95, 34, 7, 29],
    ]
    assert rows["machine"].apply(list).tolist() == [
        [3, 1, 4, 2],
        [4, 1, 2, 3],
        [1, 2, 3, 4],
        [1, 3, 2, 4],
    ]


@pytest.mark.parametrize("name", ["openshop", "openshop-4x4-11", "openshop-6x6-1"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="openshop-4x4-1"):
        load(name)


@pytest.mark.parametrize(
    ("name", "reference"),
    [
        ("openshop-4x4-1", Published(193, TAILLARD, integer=True)),
        ("openshop-4x4-2", Published(236, TAILLARD, integer=True)),
        ("openshop-4x4-10", Published(217, TAILLARD, integer=True)),
        ("openshop-5x5-1", Published(300, TAILLARD, integer=True)),
        ("openshop-5x5-10", Published(326, TAILLARD, integer=True)),
        # The file lists 438 for this one, which isn't optimal.
        ("openshop-7x7-1", Published(435, MALAPERT, integer=True)),
    ],
)
def test_open_shop(name, reference):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert reference.matches(model.objective_value)

    # Check the schedule against the data, without GAMSPy.
    duration = data.durations.set_index(["job", "machine"])["duration"].to_dict()
    operations = [
        (start, start + duration[job, machine], job, machine)
        for machine, jobs in get_schedule(model).items()
        for start, job in jobs
    ]
    assert len(operations) == len(duration) == len(data.jobs) * len(data.machines)
    assert min(operations)[0] >= 0
    for place in (2, 3):  # no two operations of a job, or on a machine, overlap
        for number in {operation[place] for operation in operations}:
            same = sorted(row for row in operations if row[place] == number)
            for (_, end, *_), (start, *_) in pairwise(same):
                assert end <= start + 1e-4
    assert reference.matches(max(end for _, end, *_ in operations))
