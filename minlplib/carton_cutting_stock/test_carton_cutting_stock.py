from dataclasses import replace

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.carton_cutting_stock.data_loader import APART, LAYERS, Data, load
from minlplib.carton_cutting_stock.gamspy_model import build_model, solve

COST = {"carton7": 191.7295481, "carton9": 205.1370794}


def optimize(data: Data) -> gp.Model:
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalGlobal
    return model


def cut_board(data: Data, model: gp.Model) -> None:
    """Cut the board of a solution, and count the boxes and the waste."""
    m = model.container
    run = m["run"].toDict()
    cuts = {p: {} for p in run}
    for (i, p, n), value in m["cut"].toDict().items():
        if value > 0.5:
            assert i not in cuts[p]
            cuts[p][i] = int(n)
    papers = {p: int(w) for (w, p), value in m["paper"].toDict().items() if value > 0.5}
    boxes = dict.fromkeys(data.orders.index, 0)
    cost = 0
    for p, pieces in cuts.items():
        if p not in papers:
            assert not pieces
            continue
        assert 1 <= len(pieces) <= data.most_orders
        assert sum(pieces.values()) <= data.most_pieces
        assert data.min_run - 1e-6 <= run[p] <= data.max_run + 1e-6
        assert tuple(sorted(pieces)) not in data.apart
        assert all((i, p) in data.allowed for i in pieces)
        used = sum(n * data.orders.loc[i, "width"] for i, n in pieces.items())
        assert data.min_waste <= papers[p] - used <= data.max_waste
        cost += data.pattern_cost
        cost += data.waste_cost[p] * run[p] * (papers[p] - used) / 1000
        for i, n in pieces.items():
            boxes[i] += n * run[p] * 1000 / data.orders.loc[i, "length"]
    assert cost == pytest.approx(model.objective_value, abs=1e-3)
    for i, count in boxes.items():
        ordered = data.orders.loc[i, "boxes"]
        assert ordered * (1 - 1e-6) <= count <= (1 + data.extra) * ordered * (1 + 1e-6)


@pytest.mark.parametrize("name", COST)
def test_carton_cutting_stock(name: str):
    data = load(name)
    model = optimize(data)
    assert Published(COST[name], f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(COST[name], abs=1e-5)
    cut_board(data, model)


@pytest.mark.parametrize(
    "change",
    [
        {"most_pieces": 3},
        {"min_run": 800},
        {"min_run": 900, "extra": 0.35},
        {"extra": 0.05},
    ],
    ids=lambda change: "-".join(change),
)
def test_limits(change: dict):
    # These limits don't matter in the published instance, so make them stricter.
    data = replace(load("carton7"), **change)
    model = optimize(data)
    assert model.objective_value > COST["carton7"] + 0.01
    cut_board(data, model)


@pytest.mark.parametrize("change", [{"most_orders": 1}, {"max_waste": 80}], ids=str)
def test_no_solution(change: dict):
    model = build_model(replace(load("carton7"), **change))
    solve(model)
    assert model.status == gp.ModelStatus.IntegerInfeasible


def test_other_board():
    # These are the costs if each order gets exactly the board it needs.
    data = load("carton7")
    first = {"1", "2", "6", "7"}
    fitting = [
        (i, p)
        for orders, patterns in [(first, "123"), ({"3", "4"}, "45"), ({"5"}, "678")]
        for i in sorted(orders)
        for p in patterns
    ]
    assert optimize(replace(data, allowed=fitting)).objective_value == pytest.approx(
        179.3897, abs=1e-3
    )
    # Orders 5 and 9 have the same board, and it helps to cut them together.
    data = load("carton9")
    apart = [pair for pair in data.apart if pair not in APART["carton9"]]
    assert optimize(replace(data, apart=apart)).objective_value == pytest.approx(
        191.8771, abs=1e-3
    )


def test_data():
    seven, nine = load("carton7"), load("carton9")
    assert nine.orders.loc[seven.orders.index].equals(seven.orders)
    assert nine.orders[["boxes", "length", "width"]].sum().to_list() == [
        17000,
        11210,
        3771,
    ]
    assert (nine.orders[LAYERS] == "O1").sum().to_list() == [4, 6, 4]
    assert len(seven.apart) == 14
    assert len(nine.apart) == 27
    assert len(seven.allowed) == 19
    assert len(nine.allowed) == 25
    costs = [0.45045] * 3 + [0.55275] * 2 + [0.49725] * 3
    assert seven.waste_cost.to_list() == pytest.approx(costs)
    costs = [0.45045] * 3 + [0.55275] * 3 + [0.49725] * 2
    assert nine.waste_cost.to_list() == pytest.approx(costs)
