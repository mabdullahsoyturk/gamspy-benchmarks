from pathlib import Path

import gamspy as gp
import pandas as pd
import pytest

from common.reference import Proven, Published
from miplib.network_design import data_loader
from miplib.network_design.data_loader import Data, load
from miplib.network_design.gamspy_model import build_model, solve


def check(data: Data, reference: Proven | Published):
    model = build_model(data)
    solve(model)
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    assert model.objective_estimation > model.objective_value * (1 - 1e-5)
    assert reference.matches(model.objective_value)
    check_solution(data, model)


def check_solution(data: Data, model: gp.Model):
    m = model.container
    flow = m["flow"].records.iloc[:, :5].set_axis([*"seij", "a"], axis=1)
    flow = flow[flow["a"] > 1e-6]
    ends = {row[0]: {row[1], row[2]} for row in data.links.to_numpy().tolist()}
    assert all({i, j} == ends[e] for _, e, i, j in flow.iloc[:, :4].to_numpy())
    # Each node gets the demand from the source, and the source sends everything.
    arrives = flow.groupby(["s", "j"], observed=True)["a"].sum()
    leaves = flow.groupby(["s", "i"], observed=True)["a"].sum()
    demand = data.demands.groupby(["from", "to"])["value"].sum()
    for source, sent in data.demands.groupby("from")["value"].sum().items():
        for node in data.nodes:
            gets = arrives.get((source, node), 0) - leaves.get((source, node), 0)
            wants = -sent if node == source else demand.get((source, node), 0)
            assert gets == pytest.approx(wants, abs=1e-3)

    install = m["install"].records.iloc[:, :3]
    install = install.set_axis(["link", "module", "number"], axis=1).round()
    modules = data.modules.astype({"link": str, "module": str}).merge(
        install.astype({"link": str, "module": str}), how="left"
    )
    modules["number"] = modules["number"].fillna(0)
    capacity = (modules["capacity"] * modules["number"]).groupby(modules["link"]).sum()
    used = flow.groupby("e", observed=True)["a"].sum()
    assert all(used[link] <= capacity[link] + 1e-3 for link in used.index)
    if data.only_one:
        assert modules.groupby("link")["number"].sum().max() <= 1
    routing = data.links.set_index("link")["routing"]
    cost = (modules["cost"] * modules["number"]).sum()
    cost += sum(routing[link] * amount for link, amount in used.items())
    assert cost == pytest.approx(model.objective_value, rel=1e-6)


def make_data(capacities: list[tuple[float, float]], only_one: bool) -> Data:
    """Make a triangle of the nodes a, b and c, with the same modules for all links."""
    links = [("ab", "a", "b", 0.0), ("bc", "b", "c", 0.0), ("ac", "a", "c", 1.0)]
    return Data(
        ["a", "b", "c"],
        pd.DataFrame(links, columns=["link", "from", "to", "routing"]),
        pd.DataFrame(
            [
                (link, f"m{number}", capacity, cost)
                for link in ("ab", "bc", "ac")
                for number, (capacity, cost) in enumerate(capacities, start=1)
            ],
            columns=["link", "module", "capacity", "cost"],
        ),
        pd.DataFrame(
            [("a", "b", 4.0), ("c", "b", 3.0), ("a", "c", 2.0)],
            columns=["from", "to", "value"],
        ),
        only_one,
    )


@pytest.mark.parametrize(
    ("capacities", "only_one", "cost"),
    [
        # Two links with 10 units are enough. Without the link from a to c, there is no
        # cost for the flow.
        ([(10, 50)], False, 100),
        # The links need 4 + 2 and 3 + 2 units, so each one needs two modules. The other
        # choice is three links with one module each, and 2 units of flow for 1.
        ([(4, 50)], False, 152),
        # Two small modules are cheaper than a large one, but only one is allowed.
        ([(3, 10), (6, 30)], False, 40),
        ([(3, 10), (6, 30)], True, 52),
        # A large and a small module on two links would cost only 22.
        ([(4, 10), (2, 1), (6, 30)], True, 23),
    ],
)
def test_triangle(capacities: list[tuple[float, float]], only_one: bool, cost: float):
    check(make_data(capacities, only_one), Proven(cost, "by hand"))


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "cost"), [("pdh-UUM", 10_903_843), ("pdh-UUE", 11_114_202)]
)
def test_pdh(name: str, cost: float):
    check(load(name), Proven(cost, "CPLEX"))


def test_existing_capacity(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    file = tmp_path / "small.txt"
    text = "LINKS (\n  L1 ( a b ) {} 0.00 1.00 0.00 ( 10.00 5.00 )\n)\n"
    monkeypatch.setattr(data_loader, "locate", lambda folder, name: file)
    file.write_text(text.format("0.00"))
    assert load("small-UUM").modules.to_numpy().tolist() == [["L1", "m1", 10, 5]]
    file.write_text(text.format("3.00"))
    with pytest.raises(ValueError, match="capacity at the start"):
        load("small-UUM")


@pytest.mark.download
def test_data():
    data = load("cost266-UUE")
    assert data.only_one
    assert (len(data.nodes), len(data.links), len(data.demands)) == (37, 57, 1332)
    assert data.links.iloc[0].tolist() == ["L1", "Amsterdam", "Brussels", 2.59]
    assert data.modules.iloc[1].tolist() == ["L1", "m2", 30240, 69930]
    assert data.demands.iloc[0].tolist() == ["Amsterdam", "Athens", 179]
    assert not load("ta1-UUM").only_one
