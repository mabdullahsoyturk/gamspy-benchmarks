import gamspy as gp
import pytest

from common.reference import Published
from or_library.uncapacitated_warehouse_location.data_loader import load
from or_library.uncapacitated_warehouse_location.gamspy_model import build_model

OPTIMAL = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/uncapopt.txt"


def test_parser():
    data = load("cap71")
    assert (len(data.warehouses), len(data.customers)) == (16, 50)
    assert len(data.costs) == 16 * 50


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("cap71", 932615.750),
        pytest.param(
            "cap134",
            928941.750,
            marks=[pytest.mark.download, pytest.mark.full_license],
        ),
        pytest.param(
            "capa",
            17156454.478,
            marks=[pytest.mark.download, pytest.mark.full_license],
        ),
        # Unlike for the others, this value needs binary variables.
        pytest.param(
            "capc",
            11505594.329,
            marks=[pytest.mark.download, pytest.mark.full_license],
        ),
    ],
)
def test_uncapacitated_warehouse_location(name, value):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(value, OPTIMAL)
    assert reference.matches(model.objective_value)

    # Without capacities, each customer gets everything from the cheapest warehouse in
    # use. So the warehouses in use are enough to calculate the total cost.
    use = model.container["use"].toDict()
    used = [int(i) for i, level in use.items() if level > 0.5]
    fixed_cost = data.warehouses.set_index("warehouse")["fixed_cost"]
    costs = data.costs[data.costs["warehouse"].isin(used)]
    cheapest = costs.groupby("customer")["cost"].min()
    assert len(cheapest) == len(data.customers)
    assert reference.matches(fixed_cost[used].sum() + cheapest.sum())
