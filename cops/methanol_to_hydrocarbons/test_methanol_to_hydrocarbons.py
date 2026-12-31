import gamspy as gp
import numpy as np
import pytest

from common.reference import Published
from cops.methanol_to_hydrocarbons.data_loader import Data, load
from cops.methanol_to_hydrocarbons.gamspy_model import build_model

REPORT = "COPS 3.0, Table 13.2, https://www.mcs.anl.gov/~more/cops/cops3.pdf"


def find_error(data: Data, rate: np.ndarray) -> float:
    """Return the squared error for these rates, using the Runge-Kutta method."""
    k1, k2, k3, k4, k5 = rate

    def derive(y):
        a, b, _ = y
        divisor = (k2 + k5) * a + b
        return np.array(
            [
                -(2 * k2 - k1 * b / divisor + k3 + k4) * a,
                k1 * a * (k2 * a - b) / divisor + k3 * a,
                k1 * a * (b + k5 * a) / divisor + k4 * a,
            ]
        )

    time, substance, amount = data.measured.columns
    measured = data.measured.pivot(index=time, columns=substance, values=amount)
    y = data.start.to_numpy()
    error, now = 0.0, 0.0
    for later, row in measured[data.start.index].iterrows():
        width = (later - now) / 100
        for _ in range(100):
            s1 = derive(y)
            s2 = derive(y + width / 2 * s1)
            s3 = derive(y + width / 2 * s2)
            s4 = derive(y + width * s3)
            y = y + width / 6 * (s1 + 2 * s2 + 2 * s3 + s4)
        now = later
        error += ((y - row.to_numpy()) ** 2).sum()
    return error


def test_load():
    data = load(80)
    assert data.start.to_dict() == {"oxygenates": 1, "olefins": 0, "others": 0}
    assert len(data.measured) == 51
    assert data.measured.iloc[-1].tolist() == [1.122, "others", 0.2899]


@pytest.mark.parametrize(
    "intervals", [80, pytest.param(100, marks=pytest.mark.full_license)]
)
def test_methanol_to_hydrocarbons(intervals):
    data = load(intervals)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(0.00902229, REPORT).matches(model.objective_value)

    # Another method to follow the reactions gives the same error.
    rate = model.container["rate"].toDense()
    error = find_error(data, rate)
    assert error == pytest.approx(model.objective_value, rel=1e-5)
    # Changing any of the rates makes it larger. The last one is 0, its lower bound.
    assert rate[4] == pytest.approx(0, abs=1e-9)
    for reaction, value in enumerate(rate):
        for change in (0.01, -0.01):
            changed = rate.copy()
            changed[reaction] = max(value + change, 0)
            if changed[reaction] != value:
                assert find_error(data, changed) > error


def test_fixed_rates():
    # The last rate is 0 in the optimum, so a mistake in its reaction would not show up
    # there. Compare the model with the other method for the rates in the report too.
    data = load(80)
    rate = np.array([2.69, 0.5, 3.02, 0.5, 0.5])
    model = build_model(data)
    for reaction, value in enumerate(rate, start=1):
        model.container["rate"].fx[str(reaction)] = value
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    assert model.objective_value == pytest.approx(find_error(data, rate), rel=1e-5)
