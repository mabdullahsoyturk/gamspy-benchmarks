import gamspy as gp
import pytest

from common.reference import Published
from minlplib.lake_levels.data_loader import LAKES, PERIODS, load
from minlplib.lake_levels.gamspy_model import build_model


@pytest.mark.parametrize("corrected", [False, True])
def test_lake_levels(corrected: bool):
    data = load(corrected)
    model = build_model(data)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalLocal
    if corrected:
        assert model.objective_value == pytest.approx(339.5716, abs=1e-3)
    else:
        reference = Published(350.5248, "MINLPLib, lakes")
        assert reference.matches(model.objective_value)

    # Follow the water from lake to lake and from period to period.
    storage = model.container["storage"].toDict()
    outflow = model.container["outflow"].toDict()
    distance = 0.0
    for t, period in enumerate(PERIODS):
        following = PERIODS[(t + 1) % 6]
        for k, lake in enumerate(LAKES):
            arrives = outflow[period, LAKES[k - 1]] if k else 0
            left = storage[period, lake] + arrives - outflow[period, lake]
            assert storage[following, lake] == pytest.approx(
                left + data.inflow.loc[period, lake], abs=1e-5
            )
            distance += (
                storage[period, lake] - data.storage_target.loc[period, lake]
            ) ** 2 + (
                outflow[period, lake] - data.outflow_target.loc[period, lake]
            ) ** 2
        level_2 = storage[period, "lake-2"] / 480.8
        level_3 = storage[period, "lake-3"] / 4.6
        level_4 = storage[period, "lake-4"] / 105.15
        assert level_2 > level_3 > level_4 > 550.11
        middle = (level_2 + level_3) / 2
        for lake, expected in (
            ("lake-2", 0.0841168 * (middle - 543.4) ** 2 * (level_2 - level_3) ** 0.5),
            ("lake-3", 0.1280849 * (level_3 - 543.4) ** 2 * (level_3 - level_4) ** 0.5),
            ("lake-4", 0.2605 * (level_4 - 550.11) ** 2.2),
        ):
            assert outflow[period, lake] == pytest.approx(expected, abs=1e-4)
    assert distance / 1000 == pytest.approx(model.objective_value, abs=1e-6)
