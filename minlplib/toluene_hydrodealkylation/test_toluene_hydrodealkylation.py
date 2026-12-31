import math
from itertools import pairwise

import pytest

from common.reference import Published
from minlplib.toluene_hydrodealkylation.data_loader import load
from minlplib.toluene_hydrodealkylation.gamspy_model import (
    STARTS,
    choose_starts,
    solve_from,
)

GASES = ["H2", "CH4", "benzene", "toluene", "diphenyl"]


def test_toluene_hydrodealkylation():
    # Some starts end in a worse plan. Stop at the first one that doesn't.
    data = load()
    reference = Published(5964.534084, "MINLPLib, hda, with the sign changed")
    for start in choose_starts(data, 3 * STARTS):
        model = solve_from(data, start)
        if model and reference.matches(model.objective_value):
            break
    else:
        pytest.fail("The best known profit wasn't found")

    m = model.container
    flow, t, p, size = (
        m[name].toDict() for name in ("flow", "temperature", "pressure", "size")
    )
    choose = m["choose"].toDict()
    amount = {
        s: {c: flow.get((s, c), 0.0) for c in GASES} for s in map(str, data.streams)
    }
    total = {s: sum(parts.values()) for s, parts in amount.items()}
    chosen = {s for s, value in choose.items() if value > 0.5}
    assert chosen == {"2", "10", "24", "33", "54", "59"}
    assert m["use_absorber"].toValue() == pytest.approx(0)

    # Follow the gas through the plant. First the reactor loop:
    def near(first: float, second: float, tolerance: float = 1e-4) -> None:
        assert first == pytest.approx(second, abs=tolerance)

    def same(first: str, second: str) -> None:
        for c in GASES:
            near(amount[first][c], amount[second][c])

    for names in ("1 2 7", "8 70 9 10", "11 14 15", "16 71 17", "56 57", "58 59 60"):
        streams = names.split()
        for first, second in pairwise(streams):
            same(first, second)
    for unused in ("3", "12", "23", "37", "53", "61", "63", "67", "69"):
        near(total[unused], 0)
    near(amount["1"]["H2"], 0.95 * total["1"])
    near(amount["66"]["toluene"], total["66"])
    for c in GASES:
        near(sum(amount[s][c] for s in ("7", "43", "66", "57", "60")), amount["8"][c])

    capacity = {"H2": 30, "CH4": 40, "benzene": 225, "toluene": 225, "diphenyl": 450}

    def heat(s: str, composition: dict[str, float]) -> float:
        """Return the heat of a stream in kJ per minute."""
        value = sum(capacity[c] * part for c, part in composition.items())
        return value * total[s] * 100 * t[s]

    feed = {"H2": 0.5, "CH4": 0.4, "toluene": 0.1}
    made = {"H2": 0.45, "CH4": 0.45, "benzene": 0.05, "toluene": 0.05}
    cold = {"H2": 0.4, "CH4": 0.4, "benzene": 0.1, "toluene": 0.1}
    half = {"H2": 0.5, "CH4": 0.5}
    entering = (
        heat("7", {"H2": 0.95, "CH4": 0.05})
        + heat("43", {"benzene": 0.05, "toluene": 0.95})
        + heat("66", {"toluene": 1.0})
        + heat("72", half)
    )
    assert entering == pytest.approx(heat("8", feed), rel=1e-5)
    exchanged = heat("70", feed) - heat("8", feed)
    assert exchanged == pytest.approx(heat("16", cold) - heat("71", cold), rel=1e-5)
    assert t["16"] - t["70"] >= 0.25 - 1e-6
    assert t["71"] - t["8"] >= 0.25 - 1e-6
    year = 60 * 8500 * 1e-12
    fuel = year * (heat("9", feed) - heat("70", feed))
    water = year * (heat("71", cold) - heat("17", cold))

    # Reactor
    toluene = amount["10"]["toluene"]
    used = toluene - amount["11"]["toluene"]
    conversion = used / toluene
    speed = 6.3e10 * math.exp(-26167 / (50 * (t["10"] + t["11"])))
    volume = size["adiabatic-reactor"]
    load_factor = (
        0.372
        * speed
        * volume
        * math.sqrt(toluene / 60 + 1e-4)
        / (total["10"] / 60 + 1e-4) ** 1.5
    )
    near(conversion, 1 - 1 / (1 + load_factor) ** 2)
    assert conversion <= 0.973 + 1e-6
    lost = used * 0.0036 / (1 - conversion) ** 1.544
    near(amount["11"]["benzene"], amount["10"]["benzene"] + used - lost)
    near(amount["11"]["diphenyl"], amount["10"]["diphenyl"] + lost / 2)
    near(amount["11"]["H2"], amount["10"]["H2"] - used + lost / 2)
    near(amount["11"]["CH4"], amount["10"]["CH4"] + used)
    others = sum(amount["10"][c] for c in ("benzene", "toluene", "diphenyl"))
    assert amount["10"]["H2"] >= 5 * others - 1e-5
    assert heat("11", made) - heat("10", feed) == pytest.approx(50100 * used, rel=1e-4)

    # Quench, flash and the way of the liquid through the columns
    evaporated = amount["20"]["benzene"] + amount["20"]["toluene"]
    lost_heat = heat("15", made) * (1 - total["16"] * t["16"] / (total["15"] * t["15"]))
    assert lost_heat == pytest.approx(30890 * evaporated, rel=1e-4)
    antoine = data.components[["antoine_a", "antoine_b", "antoine_c"]]

    def boiling(c: str, temperature: float) -> float:
        a, b, shift = antoine.loc[c]
        return math.exp(a - b / (100 * temperature + shift)) / 7500.6168

    for c in GASES:
        near(amount["15"][c] + amount["20"][c], amount["16"][c])
        near(amount["18"][c] + amount["19"][c], amount["17"][c])
        near(amount["20"][c] + amount["21"][c], amount["19"][c])
        near(amount["52"][c] + amount["58"][c], amount["18"][c])
        near(amount["55"][c] + amount["56"][c], amount["54"][c])
        near(amount["20"][c] * total["19"], amount["19"][c] * total["20"], 1e-3)
        near(amount["52"][c] * total["18"], amount["18"][c] * total["52"], 1e-3)
        near(amount["57"][c] + amount["60"][c], amount["72"][c])
        # The parts of a component in gas and liquid follow from its vapor pressure.
        ratio = amount["18"][c] / max(amount["19"][c], 1e-9)
        key = amount["18"]["CH4"] / amount["19"]["CH4"]
        relative = boiling(c, t["17"]) / boiling("CH4", t["17"])
        assert ratio == pytest.approx(key * relative, rel=1e-2, abs=1e-3)
    boil = sum(boiling(c, t["19"]) * amount["19"][c] for c in GASES)
    assert p["19"] == pytest.approx(boil / total["19"], rel=1e-4)

    trays = {}
    for name, start, top, bottom, light, heavy in (
        ("stabilizer-column", "25", "26", "27", "CH4", "benzene"),
        ("benzene-column", "30", "31", "32", "benzene", "toluene"),
        ("toluene-column", "33", "34", "35", "toluene", "diphenyl"),
    ):
        for c in GASES:
            near(amount[top][c] + amount[bottom][c], amount[start][c])
        assert amount[top][heavy] <= 0.05 * amount[start][heavy] + 1e-6
        near(p[bottom], boiling(heavy, t[bottom]))
        if name != "stabilizer-column":
            near(p[top], boiling(light, t[top]))
        volatility = math.sqrt(
            math.prod(
                boiling(light, t[s]) / boiling(heavy, t[s]) for s in (top, bottom)
            )
        )
        parts = (total[top] + 1e-4) / (amount[top][heavy] + 1e-4)
        parts *= (total[bottom] + 1e-4) / (amount[bottom][light] + 1e-4)
        trays[name] = 4 * math.log(parts) / math.log(volatility)
    near(total["31"], 2.08)
    assert amount["31"]["benzene"] >= 0.9997 * 2.08 - 1e-6
    assert amount["72"]["H2"] >= 0.5 * total["72"] - 1e-6

    # Compressors
    power = {}
    for name, before, after in (("purge", "56", "57"), ("recycle", "59", "60")):
        ratio = (p[after] / p[before]) ** (0.3 / 1.3)
        near(t[after], ratio * t[before])
        work = 0.3665 * (ratio - 1) * 100 * t[before] * total[before] / 60
        power[name] = work / 0.75 * 1.3 / 0.3

    # Membrane, with the driving forces of hydrogen and methane
    assert p["56"] <= p["54"]
    speeds = []
    for c, permeability in (("H2", 55.0), ("CH4", 2.3)):
        parts = {
            s: (amount[s][c] + 1e-4) / (total[s] + 1e-4) for s in ("54", "55", "56")
        }
        force = p["54"] * (parts["54"] + parts["55"]) / 2 - p["56"] * parts["56"]
        speeds.append(amount["56"][c] / force / permeability)
    assert speeds[0] == pytest.approx(speeds[1], rel=1e-3)
    assert amount["56"]["H2"] >= 0.5 * max(amount["54"]["H2"], total["56"]) - 1e-6

    # Objective
    burned = [amount[s] for s in ("28", "55")]
    trade = 19.9 * total["31"] + 11.84 * total["35"] - 2.5 * total["1"]
    trade += sum(1.08 * gas["H2"] + 3.37 * gas["CH4"] for gas in burned)
    trade -= 14 * total["66"]
    costs = [
        1.227 * power["purge"] + 4.866 + 1.155 * power["recycle"] + 7.155,
        74.3 + 1.257 * volume,
        1.126 + 0.375 * trays["stabilizer-column"],
        1.55 * trays["benzene-column"],
        3.9 + 1.12 * trays["toluene-column"],
        43.24 + 49 * total["54"],
        5171.7 * fuel + 700 * water + 22.5,
    ]
    assert 510 * trade - sum(costs) == pytest.approx(model.objective_value, rel=1e-5)
