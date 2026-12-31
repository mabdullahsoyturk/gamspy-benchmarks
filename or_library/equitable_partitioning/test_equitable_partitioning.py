import gamspy as gp
import pytest

from common.reference import Proven
from or_library.equitable_partitioning.data_loader import Data, load
from or_library.equitable_partitioning.gamspy_model import build_model, get_groups


def lowest_difference(data: Data, groups: int) -> float:
    """Return a value that no partition can beat.

    All values are integers. If an attribute has a total of 26 and there are 8 groups,
    the best split is two groups with 4 and six groups with 3.
    """
    lowest = 0.0
    for total in data.values.groupby("attribute")["value"].sum():
        average = total / groups
        lower, larger_groups = divmod(int(total), groups)
        lowest += larger_groups * (lower + 1 - average)
        lowest += (groups - larger_groups) * (average - lower)
    return lowest


def test_parser():
    data = load("epprandom1")
    assert len(data.people) == 40
    assert data.attributes == [1, 2, 3, 4, 5, 6]
    values = data.values.set_index(["person", "attribute"])["value"]
    assert values[1].tolist() == [0, 1, 0, 0, 1, 1]  # first line of the file


@pytest.mark.parametrize(
    ("name", "groups", "best"),
    [
        ("epprandom1", 8, 11.5),
        ("epprandom1", 5, 11.2),
        ("eppperf1", 8, 0),
        *(
            pytest.param(name, groups, best, marks=pytest.mark.download)
            for name, groups, best in [
                ("epprandom2", 8, 12.75),
                ("epprandom3", 8, 13.75),
                ("epprandom4", 8, 14.5),
                ("epprandom5", 8, 16.25),
                ("eppperf2", 8, 0),
                ("eppperf3", 8, 0),
                ("eppperf4", 8, 0),
                ("eppperf5", 8, 0),
                ("eppstud93", 7, 124 / 7),
            ]
        ),
    ],
)
def test_equitable_partitioning(name, groups, best):
    data = load(name)
    assert lowest_difference(data, groups) == pytest.approx(best)

    model = build_model(data, groups)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Proven(best, "equal to the lowest possible difference")
    assert reference.matches(model.objective_value)

    partition = get_groups(model)
    assert sorted(person for people in partition for person in people) == data.people
    sizes = [len(people) for people in partition]
    assert len(sizes) == groups
    assert max(sizes) - min(sizes) <= 1

    table = data.values.pivot(index="person", columns="attribute", values="value")
    difference = sum(
        (table.loc[people].sum() - table.sum() / groups).abs().sum()
        for people in partition
    )
    assert difference == pytest.approx(best)
