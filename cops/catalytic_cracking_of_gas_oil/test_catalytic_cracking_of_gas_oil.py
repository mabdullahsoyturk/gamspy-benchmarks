import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.catalytic_cracking_of_gas_oil.data_loader import Data, load
from cops.catalytic_cracking_of_gas_oil.gamspy_model import build_model

REPORT = "COPS 3.0, Table 12.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def find_error(data: Data, rate: dict[str, float]) -> float:
    """Return the squared error for these rates, using the Runge-Kutta method."""

    def derive(y):
        oil, gasoline = y
        made = rate["to gasoline"] * oil**2
        lost = rate["to other"] * oil**2
        return np.array([-made - lost, made - rate["from gasoline"] * gasoline])

    time, substance, amount = data.measured.columns
    measured = data.measured.pivot(index=time, columns=substance, values=amount)
    y = data.start.to_numpy()
    error, now = 0.0, 0.0
    for later, row in measured[data.start.index].iterrows():
        width = (later - now) / 100
        for _ in range(100):
            k1 = derive(y)
            k2 = derive(y + width / 2 * k1)
            k3 = derive(y + width / 2 * k2)
            k4 = derive(y + width * k3)
            y = y + width / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        now = later
        error += ((y - row.to_numpy()) ** 2).sum()
    return error


def test_load():
    data = load(80)
    assert data.start.to_dict() == {"gas oil": 1, "gasoline": 0}
    assert len(data.measured) == 42
    assert data.measured.iloc[-1].tolist() == [0.95, "gasoline", 0.01]


@pytest.mark.parametrize(
    "intervals", [80, pytest.param(100, marks=pytest.mark.full_license)]
)
def test_catalytic_cracking_of_gas_oil(intervals):
    data = load(intervals)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(0.00523659, REPORT).matches(model.objective_value)

    # Another method to follow the reactions gives the same error.
    rate = model.container["rate"].toDict()
    error = find_error(data, rate)
    assert error == pytest.approx(model.objective_value, rel=1e-5)
    # Changing any of the rates makes it larger.
    for reaction, value in rate.items():
        assert find_error(data, rate | {reaction: 0.99 * value}) > error
        assert find_error(data, rate | {reaction: 1.01 * value}) > error
