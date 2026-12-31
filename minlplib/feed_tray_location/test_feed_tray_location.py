import math

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.feed_tray_location.data_loader import load
from minlplib.feed_tray_location.gamspy_model import build_model


def test_feed_tray_location():
    data = load()
    model = build_model(data)
    model.solve()
    assert model.status in (
        gp.ModelStatus.Integer,
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.OptimalGlobal,
    )
    reference = Published(13.40599772, "MINLPLib, feedtray, with the sign changed")
    assert reference.matches(model.objective_value)

    m = model.container
    x, y, liquid, vapor, temperature, feed = (
        m[name].toDict()
        for name in ("x", "y", "liquid", "vapor", "temperature", "feed")
    )
    top_product = m["top_product"].toValue()
    reflux = m["reflux"].toValue()
    assert model.objective_value == pytest.approx(top_product - 50 * reflux)
    assert [stage for stage, amount in feed.items() if amount > 1e-6] == ["4"]
    assert feed["4"] == pytest.approx(100)

    def pressure(name: str, t: float) -> float:
        row = data.components.loc[name]
        z = 1 - t / row["critical_temperature"]
        curve = (
            row["wagner_a"] * z
            + row["wagner_b"] * z**1.5
            + row["wagner_c"] * z**3
            + row["wagner_d"] * z**6
        )
        return row["critical_pressure"] * math.exp(
            row["critical_temperature"] / t * curve
        )

    def vapor_heat(name: str, t: float) -> float:
        row = data.components.loc[name]
        return sum(
            row[f"heat_{n}"] * (t ** (n + 1) - 355 ** (n + 1)) / (n + 1)
            for n in range(4)
        )

    def liquid_heat(name: str, t: float) -> float:
        # Law of Clausius and Clapeyron, with a numerical slope
        slope = (
            math.log(pressure(name, t + 0.01)) - math.log(pressure(name, t - 0.01))
        ) / 0.02
        return vapor_heat(name, t) - 8.314 * t**2 * slope

    names = list(data.components.index)
    pressures = [1.2, *(1.12 - 0.04 * n / 6 for n in range(7)), 1.05]
    for stage, bar in enumerate(pressures, start=1):
        t = temperature[str(stage)]
        for name in names:
            part = x[str(stage), name] * pressure(name, t) / bar
            assert y[str(stage), name] == pytest.approx(part, rel=1e-5)
        assert sum(x[str(stage), name] for name in names) == pytest.approx(1)
        assert sum(y[str(stage), name] for name in names) == pytest.approx(1)

    # Between two stages, the vapor that rises is what the liquid that flows down, the
    # bottom product and the feed leave over. The same holds for the heat.
    bottom_product = liquid["1"]
    assert 20 - 1e-6 <= bottom_product <= 50 + 1e-6
    assert bottom_product + top_product == pytest.approx(100)
    assert liquid["9"] == pytest.approx(reflux * top_product)
    assert x["9", "benzene"] >= 0.95 - 1e-6
    for name, share in (("benzene", 0.7), ("toluene", 0.3)):
        for stage in range(1, 9):
            down = liquid[str(stage + 1)] * x[str(stage + 1), name]
            up = vapor[str(stage)] * y[str(stage), name]
            fed = 100 * share if stage >= 4 else 0
            out = bottom_product * x["1", name]
            assert up == pytest.approx(down + fed - out, abs=1e-3)

    def flow_heat(amount: float, parts: dict, stage: int, heat) -> float:
        t = temperature[str(stage)]
        return amount * sum(parts[str(stage), name] * heat(name, t) for name in names)

    for stage in range(2, 9):
        enter = flow_heat(liquid[str(stage + 1)], x, stage + 1, liquid_heat)
        enter += flow_heat(vapor[str(stage - 1)], y, stage - 1, vapor_heat)
        if stage == 4:
            enter += 70 * liquid_heat("benzene", 363.368)
            enter += 30 * liquid_heat("toluene", 363.368)
        leave = flow_heat(liquid[str(stage)], x, stage, liquid_heat)
        leave += flow_heat(vapor[str(stage)], y, stage, vapor_heat)
        assert enter == pytest.approx(leave, abs=1)  # of about 4 million kJ
