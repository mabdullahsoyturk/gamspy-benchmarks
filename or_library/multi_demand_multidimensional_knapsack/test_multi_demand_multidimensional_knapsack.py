import gamspy as gp
import pytest

from common.reference import Proven
from or_library.multi_demand_multidimensional_knapsack.data_loader import (
    load,
    load_file,
)
from or_library.multi_demand_multidimensional_knapsack.gamspy_model import (
    build_model,
    get_chosen,
)


def test_parser():
    # The description of the file format shows parts of the first six problems.
    problems = load_file("mdmkp_ct1")
    assert len(problems) == 90
    assert [len(data.demands) for data in problems[:6]] == [1, 2, 5, 1, 2, 5]

    data = problems[5]
    assert data.capacities["capacity"].tolist() == [11927, 13727, 11551, 13056, 13460]
    assert data.demands["demand"].tolist() == [13162, 13388, 12431, 12309, 10949]
    usage = data.usage.set_index(["resource", "item"])["amount"]
    assert usage[1].tolist()[:3] == [42, 41, 523]
    contribution = data.contribution.set_index(["target", "item"])["amount"]
    assert contribution[5].tolist()[-3:] == [107, 658, 636]
    assert data.profits["profit"].tolist()[:3] == [-191, -237, -183]
    assert problems[0].profits["profit"].tolist()[:3] == [835, 1102, 631]


@pytest.mark.parametrize("name", ["mdmkp_ct1", "mdmkp_ct1-0", "mdmkp_ct1-91"])
def test_unknown_problem(name):
    with pytest.raises(ValueError, match="mdmkp_ct1-1 to mdmkp_ct1-90"):
        load(name)


@pytest.mark.parametrize(
    ("name", "best"),
    [
        ("mdmkp_ct1-2", 28384),
        ("mdmkp_ct1-3", 21892),
        ("mdmkp_ct1-9", 26280),
        ("mdmkp_ct1-12", 10625),
    ],
)
def test_multi_demand_multidimensional_knapsack(name, best):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Proven(best, "solved to optimality with CPLEX", integer=True)
    assert reference.matches(model.objective_value)

    chosen = get_chosen(model)
    assert data.profits.set_index("item")["profit"][chosen].sum() == best
    used = data.usage[data.usage["item"].isin(chosen)]
    used = used.groupby("resource")["amount"].sum()
    assert (used <= data.capacities.set_index("resource")["capacity"]).all()
    reached = data.contribution[data.contribution["item"].isin(chosen)]
    reached = reached.groupby("target")["amount"].sum()
    assert (reached >= data.demands.set_index("target")["demand"]).all()
