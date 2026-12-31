from dataclasses import replace
from math import exp, prod

import gamspy as gp
import pytest

from common.reference import Published
from minlplib.reactor_network_synthesis.data_loader import Data, load
from minlplib.reactor_network_synthesis.gamspy_model import build_model, solve

VALUES = {"ex8_3_2": 0.41233018, "ex8_3_9": 0.76300193, "ex8_3_13": 43.08947815}


def check(data: Data, model: gp.Model):
    """Follow each component through the network, and compute the objective."""
    m = model.container
    into, between, out, volume, concentration = (
        m[name].toDict()
        for name in ("into", "between", "out", "volume", "concentration")
    )
    temperature = m["temperature"].toDict() if data.temperatures else {}
    for values in (into, between, out):
        assert min(values.values()) >= 0
        assert max(values.values()) <= data.most_flow
    assert min(volume.values()) >= 0
    assert max(volume.values()) <= data.most_volume
    if data.total_volume:
        assert sum(volume.values()) == pytest.approx(data.total_volume)
    for value in temperature.values():
        assert data.temperatures[0] <= value <= data.temperatures[1]

    feeds, reactors = data.feeds, list(volume)
    for feed, flow in feeds["flow"].items():
        assert sum(into[feed, r] for r in reactors) == pytest.approx(flow)
    for r in reactors:
        leaves = out[r] + sum(between[r, q] for q in reactors)
        arrives = sum(into[f, r] for f in feeds.index)
        arrives += sum(between[q, r] for q in reactors)
        assert arrives == pytest.approx(leaves, abs=1e-6)
        speeds = {
            j: factor
            * (exp(-energy / (1.987 * temperature[r])) if temperature else 1)
            * prod(
                max(concentration[r, i], 0) ** power
                for i, power in data.exponent[j].items()
            )
            for j, (factor, energy) in data.reactions.iterrows()
        }
        for i in data.change.index:
            amount = sum(into[f, r] * feeds.loc[f, i] for f in feeds.index)
            amount += sum(between[q, r] * concentration[q, i] for q in reactors)
            made = sum(data.change.loc[i, j] * speed for j, speed in speeds.items())
            assert amount + volume[r] * made == pytest.approx(
                concentration[r, i] * leaves, abs=1e-5
            )

    flow = sum(out.values())
    assert flow == pytest.approx(feeds["flow"].sum())
    product = sum(out[r] * concentration[r, data.product] for r in reactors) / flow
    objective = data.product_value * product - data.volume_cost * sum(volume.values())
    assert objective == pytest.approx(model.objective_value, abs=1e-6)


@pytest.mark.parametrize(("name", "reference"), VALUES.items())
def test_reactor_network_synthesis(name: str, reference: float):
    data = load(name)
    model = build_model(data)
    solve(model)
    assert model.status == gp.ModelStatus.OptimalLocal
    assert Published(reference, f"MINLPLib, {name}").matches(model.objective_value)
    assert model.objective_value == pytest.approx(reference, rel=1e-7)
    check(data, model)


def test_one_reactor():
    # A single reactor of volume 100 has the concentrations x of A and 1 - x of B, with
    # 100 (0.45 - x) = 100 x (1 - x). So x (2 - x) = 0.45.
    data = replace(load("ex8_3_9"), reactors=1)
    model = build_model(data)
    solve(model, tries=3)
    check(data, model)
    assert model.objective_value == pytest.approx((1 - 0.45) ** 0.5)


@pytest.mark.parametrize(
    ("name", "masses"),
    [("ex8_3_2", [1, 1, 1, 2]), ("ex8_3_9", [1, 1]), ("ex8_3_13", [1, 1, 2, 2])],
)
def test_mass(name: str, masses: list[int]):
    # A molecule made from two others has the mass of both, so no mass gets lost.
    change = load(name).change
    assert (change.mul(masses, axis=0).sum() == 0).all()
