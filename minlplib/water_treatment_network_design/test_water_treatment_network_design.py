import gamspy as gp
import pytest

from common.reference import Published
from minlplib.water_treatment_network_design.data_loader import load
from minlplib.water_treatment_network_design.gamspy_model import solve


def test_water_treatment_network_design():
    data = load()
    model = solve(data)
    assert model.status == gp.ModelStatus.Integer
    reference = Published(348337.0417, "MINLPLib, watertreatnd_flow")
    assert reference.matches(model.objective_value)
    assert model.objective_value == pytest.approx(348337.0417, abs=0.02)

    m = model.container
    into, away, between, out, dirt = (
        m[name].toDict() for name in ("into", "away", "between", "out", "dirt")
    )
    names = list(data.units.index)
    for values in (into, away, between, out, dirt):
        assert min(values.values()) >= 0
    for stream, flow in data.streams["water"].items():
        assert away[stream] + sum(into[stream, k] for k in names) == pytest.approx(flow)

    # Follow the water and each contaminant.
    cost = 0
    flows = {}
    for k in names:
        flows[k] = sum(into[i, k] for i in names) + sum(between[q, k] for q in names)
        leaves = out[k] + sum(between[k, q] for q in names)
        assert flows[k] == pytest.approx(leaves, abs=1e-6)
        unit = data.units.loc[k]
        if flows[k] > 1e-6:
            assert unit["least_flow"] - 1e-6 <= flows[k] <= data.most_flow
            cost += unit["investment_cost"] * flows[k] ** data.exponent
            cost += unit["operating_cost"] * flows[k]
    assert cost == pytest.approx(model.objective_value, abs=0.02)
    for j, limit in data.limit.items():
        share = data.streams[j] / data.streams["water"]
        after = {k: (1 - data.removal.loc[k, j]) * dirt[k, j] for k in names}
        for k in names:
            arrives = sum(share[i] * into[i, k] for i in names)
            arrives += sum(after[q] * between[q, k] for q in names)
            assert arrives == pytest.approx(dirt[k, j] * flows[k], abs=1e-6)
        total = sum(share[i] * away[i] for i in names)
        total += sum(after[k] * out[k] for k in names)
        assert total <= limit + 1e-6


def test_data():
    # Together, the streams bring this much of each contaminant.
    data = load()
    assert data.streams.sum().to_list() == [60, 9, 4, 3, 4]
    assert data.removal.sum().to_list() == pytest.approx([1.75, 3.55, 3.8, 2.6])
    assert data.removal.sum(axis=1).to_list() == pytest.approx(
        [2.5, 2.2, 2.5, 2.25, 2.25]
    )
    assert data.removal.loc["4"].to_list() == [0, 0.60, 0.80, 0.85]
    assert data.limit.to_list() == [3] * 4
    assert data.most_flow == 40
    assert data.units["least_flow"].to_list() == [5, 3, 4, 3, 1]
    assert data.units["operating_cost"].to_list() == [8000] * 5
    assert data.units["investment_cost"].to_list() == [1500, 1000, 4000, 3000, 3000]
