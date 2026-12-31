import gamspy as gp
import pytest

from common.reference import Published
from minlplib.opec_oil_trade.data_loader import Data, load
from minlplib.opec_oil_trade.gamspy_model import build_model

OPTIMAL = (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)


def test_target_price():
    data = load()
    model = build_model(data, "target price")
    model.solve()
    assert model.status in OPTIMAL
    reference = Published(0, "MINLPLib, otpop")
    assert model.objective_value == pytest.approx(reference.value, abs=1e-6)
    _check(data, model)


@pytest.mark.parametrize("start", [3, 10, 40])
def test_wealth(start: float):
    data = load()
    model = build_model(data, start=start)
    model.solve()
    assert model.status in OPTIMAL
    assert _check(data, model) == pytest.approx(model.objective_value)
    assert model.objective_value == pytest.approx(4217.7978, abs=1e-3)


def _check(data: Data, model: gp.Model) -> float:
    """Follow the market year by year from the prices, and return the wealth."""
    price = {
        int(year): value for year, value in model.container["price"].toDict().items()
    }
    sales = model.container["sales"].toDict()
    others = (data.first_demand - data.first_sales) / price[1974] ** 0.2
    money = in_ground = 0.0
    spending, demand = data.first_spending, data.first_demand
    for year in data.years:
        if year > 1974:
            expected = 0.5 * price[year - 4] + 0.3 * price[year - 5]
            expected += 0.2 * price[year - 6]
            others += 0.04 * demand * (expected - 3) / (9 - 3) / 9**0.2
            demand *= 1.04
            spending *= 1.07
        sold = demand - others * price[year] ** 0.2
        assert sold == pytest.approx(sales[str(year)], abs=1e-6)
        assert -1e-6 <= sold <= data.capacity[year] + 1e-6
        assert price[year] >= 1 - 1e-6
        money = money * 1.03 + 0.365 * 0.75 * price[year] * sold - spending
        in_ground += 0.365 * (data.capacity[year] - sold)
    return money + 0.25 * in_ground * price[1990]
