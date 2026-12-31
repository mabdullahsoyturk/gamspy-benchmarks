import gamspy as gp
import pytest

from common.reference import Published
from or_library.capacitated_warehouse_location.data_loader import load, names
from or_library.capacitated_warehouse_location.gamspy_model import build_model

OPTIMAL = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/capopt.txt"


def test_parser():
    data = load("cap41")
    assert (len(data.warehouses), len(data.customers)) == (16, 50)
    assert set(data.warehouses["capacity"]) == {5000}


def test_names():
    # 37 files with one problem, and three files with four problems
    found = names()
    assert len(found) == 37 + 3 * 4
    assert [name for name in found if "-" in name] == [
        "capa-8000",
        "capa-10000",
        "capa-12000",
        "capa-14000",
        "capb-5000",
        "capb-6000",
        "capb-7000",
        "capb-8000",
        "capc-5000",
        "capc-5750",
        "capc-6500",
        "capc-7250",
    ]


@pytest.mark.parametrize("name", ["capa", "capa-5000"])
def test_unknown_capacity(name):
    with pytest.raises(ValueError, match="capa-8000"):
        load(name)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("cap41", 1040444.375),
        pytest.param("cap64", 1045650.250, marks=pytest.mark.download),
        pytest.param(
            "cap134",
            928941.750,
            marks=[pytest.mark.download, pytest.mark.full_license],
        ),
        pytest.param(
            "capa-14000",
            17160439.012,
            marks=[pytest.mark.download, pytest.mark.full_license],
        ),
    ],
)
def test_capacitated_warehouse_location(name, value):
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status == gp.ModelStatus.OptimalGlobal
    reference = Published(value, OPTIMAL)
    assert reference.matches(model.objective_value)

    # Check the solution against the data, without GAMSPy.
    use = model.container["use"].toDict()
    used = {int(i) for i, level in use.items() if level > 0.5}
    supply = {
        (int(j), int(i)): level
        for (j, i), level in model.container["supply"].toDict().items()
        if level > 1e-6
    }
    demand = data.customers.set_index("customer")["demand"]
    warehouses = data.warehouses.set_index("warehouse")
    cost = data.costs.set_index(["customer", "warehouse"])["cost"]
    assert {i for _, i in supply} <= used
    for j in demand.index:
        assert sum(supply.get((j, i), 0) for i in used) == pytest.approx(1)
    for i in used:
        load_of_i = sum(demand[j] * supply.get((j, i), 0) for j in demand.index)
        assert load_of_i <= warehouses["capacity"][i] + 1e-3
    total = sum(warehouses["fixed_cost"][i] for i in used)
    total += sum(cost[key] * share for key, share in supply.items())
    assert reference.matches(total)
