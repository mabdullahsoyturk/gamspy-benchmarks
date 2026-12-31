import gamspy as gp
import pytest

from common.reference import Published
from minlplib.pump_configuration.data_loader import load
from minlplib.pump_configuration.gamspy_model import build_model


def test_pump_configuration():
    data = load()
    model = build_model(data)
    model.solve(options=gp.Options(relative_optimality_gap=0))
    assert model.status in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalGlobal)
    reference = Published(128893.741, "MINLPLib, ex1252")
    assert reference.matches(model.objective_value)

    # Calculate power and pressure of each pump from its speed and flow.
    m = model.container
    lines, in_series, speed, flow = (
        m[symbol].toDict() for symbol in ("lines", "in_series", "speed", "flow")
    )
    moved, cost = 0.0, 0.0
    for name, pump in data.pumps.iterrows():
        parallel, series = round(lines[name]), round(in_series[name])
        assert 0 <= parallel <= data.most_lines
        assert 0 <= series <= data.most_in_series
        s, q = speed[name], flow[name]
        assert -1e-9 <= s <= 1 + 1e-9 and q >= -1e-9
        if parallel == 0:
            continue
        power = (
            pump["power_a"] * s**3
            + pump["power_b"] * s**2 * q
            - pump["power_c"] * s * q**2
        )
        pressure = (
            pump["pressure_a"] * s**2
            + pump["pressure_b"] * s * q
            - pump["pressure_c"] * q**2
        )
        assert 0 <= power <= pump["most_power"] + 1e-6
        assert pressure * series == pytest.approx(data.pressure, abs=1e-3)
        moved += q * parallel
        cost += (pump["fixed_cost"] + pump["power_cost"] * power) * parallel * series
    assert moved == pytest.approx(data.flow, abs=1e-4)
    assert cost == pytest.approx(model.objective_value, rel=1e-6)
