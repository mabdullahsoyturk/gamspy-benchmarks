from dataclasses import replace

import gamspy as gp
import pytest

from common.reference import Published
from miplib.cash_management.data_loader import Data, load
from miplib.cash_management.gamspy_model import build_models, solve_by_machine

PUBLISHED = {
    "5_25_1": Published(140606.91, "Dip, atm_cpx11.3600.txt"),
    "20_100_1": Published(2463621.57727541, "MIPLIB 2017, atm20-100"),
}


def difference(data: Data, m: gp.Container) -> float:
    """Compute the forecasts from x, y and u, check all rules, and add up."""
    y, u = m["y"].toDict(), m["u"].toDict()
    short = m["short"].toDict()
    x = {}
    for (machine, step), chosen in m["choose"].toDict().items():
        if chosen > 0.5:
            assert machine not in x
            x[machine] = int(step) / 10

    spent = dict.fromkeys(data.budget.index, 0.0)
    total = 0.0
    for machine, most in data.most_shortages.items():
        assert 0 <= y[machine] <= 1 and u[machine] >= 0
        shortages = 0
        for day, row in data.forecast.loc[machine].iterrows():
            net = (
                row["x"] * x[machine]
                + row["y"] * y[machine]
                + row["xy"] * x[machine] * y[machine]
                + row["u"] * u[machine]
                + row["constant"]
            )
            assert net >= -row["largest_shortage"] * (1 + 1e-6)
            if net < -0.1:
                shortages += 1
                assert short[machine, day] > 0.5
            spent[day] += net
            total += abs(net)
        assert shortages <= most
    for day, net in spent.items():
        assert net <= data.budget[day] + 0.01
    return total


def test_data():
    data = load()
    assert data.most_shortages.to_dict() == {
        "ATM0": 7,
        "ATM1": 14,
        "ATM2": 8,
        "ATM3": 7,
        "ATM4": 15,
    }
    assert (len(data.budget), data.budget["DATE0"]) == (25, 1084)
    first = data.forecast.loc[("ATM0", "DATE0")]
    assert first.to_list() == [2822, 1984, -1984, 1045, 593, 780]
    assert (data.forecast["y"] == -data.forecast["xy"]).all()


def test_one_model():
    data = load()
    model, _ = build_models(data)
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=1e-6))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert PUBLISHED["5_25_1"].matches(model.objective_value)
    assert difference(data, model.container) == pytest.approx(model.objective_value)


def test_largest_shortage():
    """With 15% smaller limits for the shortages, the solution changes."""
    data = load()
    forecast = data.forecast.copy()
    forecast["largest_shortage"] *= 0.85
    data = replace(data, forecast=forecast)
    model, _ = build_models(data)
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=1e-6))
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value > 141000
    assert difference(data, model.container) == pytest.approx(model.objective_value)


def test_by_machine():
    data = load()
    model, new_plan = build_models(data)
    bound = solve_by_machine(model, new_plan)
    assert PUBLISHED["5_25_1"].matches(model.objective_value)
    assert 140000 <= bound <= 140606.92
    assert difference(data, model.container) == pytest.approx(model.objective_value)


@pytest.mark.download
@pytest.mark.full_license
def test_miplib():
    data = load("20_100_1")
    model, new_plan = build_models(data)
    bound = solve_by_machine(model, new_plan)
    assert PUBLISHED["20_100_1"].matches(model.objective_value)
    assert 0.998 * 2463621.58 <= bound <= 2463621.58
    assert difference(data, model.container) == pytest.approx(model.objective_value)
