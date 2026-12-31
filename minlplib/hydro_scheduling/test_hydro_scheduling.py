from dataclasses import replace

import pytest

from common.reference import Published
from minlplib.hydro_scheduling.data_loader import Data, load
from minlplib.hydro_scheduling.gamspy_model import build_models, solve

PROFIT = {
    "hydroenergy1": 209721.0066,
    "hydroenergy2": 371811.847,
    "hydroenergy3": 744963.7246,
}


def follow_water(data: Data, run: dict, flow: dict, spill: dict) -> float:
    """Follow the water through all hours, and return the profit."""
    plants = data.plants
    volume = plants["start_volume"].to_dict()
    above = {i: [j for j in volume if plants.loc[j, "flows_to"] == i] for i in volume}
    profit = 0
    before = dict.fromkeys(volume)
    for t, price in data.prices.items():
        for i in volume:
            volume[i] += data.inflows.loc[t].get(i, 0) - flow[i, str(t)]
            assert spill[i, str(t)] >= -1e-9
            volume[i] -= spill[i, str(t)]
            volume[i] += sum(flow[j, str(t)] + spill[j, str(t)] for j in above[i])
        for i, plant in plants.iterrows():
            assert plant["min_volume"] - 1e-5 <= volume[i] <= plant["max_volume"] + 1e-5
            now = flow[i, str(t)]
            if before[i] is not None:
                assert abs(now - before[i][0]) <= data.ramp * plant["max_flow"] + 1e-6
            on = round(run[i, str(t)])
            if on:
                level = plant["level_per_volume"] * volume[i]
                if plant["flows_to"] in volume:
                    other = plant["flows_to"]
                    level -= plants.loc[other, "level_per_volume"] * volume[other]
                power = (plant["base_yield"] + plant["level_effect"] * level) * now
                assert plant["min_flow"] - 1e-6 <= now <= plant["max_flow"] + 1e-6
                assert plant["min_power"] - 1e-3 <= power <= plant["max_power"] + 1e-3
                profit += price * power
                if before[i] is None or not before[i][1]:
                    profit -= data.start_cost * plant["max_power"]
            else:
                assert now == pytest.approx(0, abs=1e-9)
            before[i] = now, on
    assert list(volume.values()) == pytest.approx(plants["start_volume"].to_list())
    return profit


@pytest.mark.parametrize(
    "name",
    [
        "hydroenergy1",
        "hydroenergy2",
        pytest.param("hydroenergy3", marks=pytest.mark.full_license),
    ],
)
def test_hydro_scheduling(name: str):
    data = load(name)
    exact, linear = build_models(data)
    profits = solve(exact, linear)
    assert max(profits) == pytest.approx(exact.objective_value)
    assert Published(PROFIT[name], f"MINLPLib, {name}").matches(exact.objective_value)
    assert exact.objective_value == pytest.approx(PROFIT[name], abs=0.01)
    m = exact.container
    values = (m[key].toDict() for key in ("run", "flow", "spill"))
    assert follow_water(data, *values) == pytest.approx(exact.objective_value, abs=0.1)


def test_limits():
    # These limits don't matter in the published instance, so make them stricter.
    data = load("hydroenergy1")
    plants = data.plants.assign(min_power=data.plants["max_power"] * 0.7)
    data = replace(data, plants=plants, ramp=0.4)
    exact, linear = build_models(data)
    solve(exact, linear)
    assert exact.objective_value < PROFIT["hydroenergy1"] - 1
    m = exact.container
    values = (m[key].toDict() for key in ("run", "flow", "spill"))
    assert follow_water(data, *values) == pytest.approx(exact.objective_value, abs=0.1)


def test_first_hour():
    # With high prices at the start, plants run in the first hour and pay for the start.
    data = load("hydroenergy1")
    prices = data.prices.copy()
    prices.iloc[:4] = 100
    data = replace(data, prices=prices)
    exact, linear = build_models(data)
    solve(exact, linear)
    m = exact.container
    run, flow, spill = (m[key].toDict() for key in ("run", "flow", "spill"))
    assert run["1", "1"] == pytest.approx(1)
    profit = follow_water(data, run, flow, spill)
    assert profit == pytest.approx(exact.objective_value, abs=0.1)


def test_data():
    # The sums of the numbers in the source file
    data = load("hydroenergy3")
    assert data.plants["flows_to"].fillna("").to_list() == [
        "2",
        "4",
        "4",
        "5",
        "7",
        "7",
        "",
    ]
    totals = data.plants.drop(columns="flows_to").sum()
    assert totals.to_dict() == pytest.approx(
        {
            "level_effect": 18.020687,
            "level_per_volume": 1.6212375,
            "base_yield": 1387.01353,
            "min_volume": 104.19,
            "max_volume": 226.62,
            "start_volume": 181.29,
            "min_power": 183.62,
            "max_power": 1123.26,
            "min_flow": 751.55 * 0.0036,
            "max_flow": 5705.06 * 0.0036,
        }
    )
    assert data.prices.sum() == pytest.approx(1877.256)
    assert data.inflows.sum().to_list() == pytest.approx(
        [13.698, 3.7152, 0.2592, 2.676, 0.3432, 12.096]
    )
