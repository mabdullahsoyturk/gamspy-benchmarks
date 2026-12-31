import math
from itertools import product

import pandas as pd
import pytest

from common.reference import Published
from minlplib.emission_pooling.data_loader import Data, load
from minlplib.emission_pooling.gamspy_model import build_model, solve

# The published values are for a model with a mistake. See test_published_value.
REFERENCES = {
    "epa1": Published(280.8056, "MINLPLib, instance pooling_epa1"),
    "epa3": Published(14965.2589, "MINLPLib, instance pooling_epa3"),
}
OUR_VALUES = {"epa1": 279.4129, "epa3": 14902.97}


def between(x: float, least: float, most: float) -> float:
    return min(max(x, least), most)


def compute_emissions(data: Data, q: pd.Series) -> dict[str, float]:
    """Compute the emissions of a fuel from its qualities, as the EPA describes it."""
    e200 = between(q["e200"], 33, 65.52)
    aromatics = between(q["aromatics"], 18, 46)
    e300 = min(max(q["e300"], 72), between(79.75 + 0.385 * q["aromatics"], 83.6, 94))
    voc = {
        **q,
        "e200_voc": e200,
        "e300_voc": e300,
        "aromatics_voc": aromatics,
        "e200_voc_squared": e200**2,
        "e300_voc_squared": e300**2,
        "aromatics_e300": aromatics * e300,
    }
    sulfur = between(q["sulfur"], 10, 450)
    aromatics_nox = between(q["aromatics"], 18, 36.8)
    olefins = between(q["olefins"], 3.77, 19)
    other = {
        **q,
        "e300_capped": min(q["e300"], 95),
        "aromatics_toxic": max(q["aromatics"], 10),
        "sulfur_nox": sulfur,
        "aromatics_nox": aromatics_nox,
        "olefins_nox": olefins,
        "sulfur_nox_squared": sulfur**2,
        "aromatics_nox_squared": aromatics_nox**2,
        "olefins_nox_squared": olefins**2,
    }
    emissions = {}
    for pollutant, base in data.base.iterrows():
        factors = voc if pollutant == "voc" else other
        total = 0
        for car in ("normal", "higher"):
            c = data.coefficients[car][pollutant]
            exponent = c["constant"] + sum(
                c[name] * factors[name] for name in c.index if name != "constant"
            )
            extra = 1
            if pollutant == "voc":
                if q["e200"] < 33:
                    slope = c["e200_voc"] + 66 * c["e200_voc_squared"]
                    extra += slope * (q["e200"] - 33)
                slope = c["aromatics_voc"] + c["aromatics_e300"] * e300
                if q["aromatics"] < 18:
                    extra += slope * (max(q["aromatics"], 10) - 18)
                if q["aromatics"] > 46:
                    extra += slope * (q["aromatics"] - 46)
                if q["e300"] < 72:
                    slope = c["e300_voc"] + 2 * c["e300_voc_squared"] * e300
                    slope += c["aromatics_e300"] * aromatics
                    extra += slope * (q["e300"] - 72)
            if pollutant == "nox":
                for end in (10, 450):
                    if (q["sulfur"] < end) == (end == 10):
                        slope = c["sulfur_nox"] + 2 * end * c["sulfur_nox_squared"]
                        extra += slope * (q["sulfur"] - end)
                if q["aromatics"] < 18:
                    slope = c["aromatics_nox"] + 36 * c["aromatics_nox_squared"]
                    extra += slope * (max(q["aromatics"], 10) - 18)
                if q["olefins"] > 19:
                    slope = c["olefins_nox"] + 38 * c["olefins_nox_squared"]
                    extra += slope * (q["olefins"] - 19)
            total += base[car] * math.exp(exponent) * extra
        emissions[pollutant] = base["amount"] * total
    return emissions


def compute_evaporation(q: pd.Series) -> tuple[float, float]:
    """Return the evaporated organic compounds and the evaporated benzene."""
    r, benzene, mtbe = q["rvp"], q["benzene"], q["mtbe"]
    factors = [1.75021, -0.603184 * r, -0.0402619 * mtbe, 0.0738116 * r**2]
    factors += [0.0116427 * r * mtbe, -0.00255327 * r**3, -0.0010494 * r**2 * mtbe]
    return 1000 * (1.2269 - 0.3534 * r + 0.0318 * r**2), 10 * benzene * sum(factors)


def compute_profit(data: Data, m, check_voc: bool = True) -> float:
    """Follow all flows, check every limit, and add up the profit."""
    share, flow, direct = (m[name].toDict() for name in ("share", "flow", "direct"))
    used = dict.fromkeys(data.feeds.index, 0)
    into = {}
    for j in data.products.index:
        into[j] = dict.fromkeys(data.feeds.index, 0)
        for i, to in data.pipes.itertuples(index=False):
            if to in data.pools.index:
                into[j][i] += share.get((i, to), 0) * flow.get((to, j), 0)
            elif to == j:
                into[j][i] += direct.get((i, j), 0)
        for i, x in into[j].items():
            used[i] += x
    for i, feed in data.feeds.iterrows():
        assert feed["least"] - 1e-4 <= used[i] <= feed["most"] + 1e-4
    for pool, size in data.pools.items():
        assert sum(x for (a, _), x in flow.items() if a == pool) <= size + 1e-4
        shares = [x for (_, a), x in share.items() if a == pool]
        assert sum(shares) == pytest.approx(1)

    profit = -sum(data.feeds["cost"][i] * x for i, x in used.items())
    for j, row in data.products.iterrows():
        amount = sum(into[j].values())
        assert row["least"] - 1e-4 <= amount <= row["most"] + 1e-4
        profit += row["price"] * amount
        if amount < 1e-3:
            continue
        shares = pd.Series(into[j]) / amount
        q = shares @ data.feed_quality
        q["rvp"] = (shares @ data.feed_quality["rvp"] ** 1.25) ** 0.8
        limits = data.limits.loc[j]
        assert (q >= limits["least"] - 1e-3).all()
        assert (q <= limits["most"] + 1e-3).all()
        emissions = compute_emissions(data, q)
        voc, benzene = compute_evaporation(q)
        most = data.most_emissions
        if check_voc:
            assert emissions["voc"] + voc <= most["voc"] + 0.01
        assert emissions["nox"] <= most["nox"] + 0.01
        toxic = sum(x for name, x in emissions.items() if name not in ("voc", "nox"))
        assert toxic + benzene + 0.003355 * emissions["voc"] <= most["toxic"] + 0.001
    return profit


@pytest.mark.parametrize("name", ["epa1", "epa3"])
def test_emission_pooling(name):
    data = load(name)
    model = build_model(data)
    profit = solve(model)
    assert profit == pytest.approx(OUR_VALUES[name], rel=1e-5)
    assert compute_profit(data, model.container) == pytest.approx(profit, abs=0.05)


@pytest.mark.parametrize("name", ["epa1", "epa3"])
def test_published_value(name):
    """With a mistake of the source, our model gives the published values.

    The source defines an equation that links the vapor pressure of a product to the
    evaporated compounds, but doesn't add it to the model. So the solver can always
    take the smallest amount, which is at the lowest pressure, 6.4.
    """
    data = load(name)
    model = build_model(data)
    m = model.container
    j = m["j"]
    evaporated = 1000 * (1.2269 - 0.3534 * 6.4 + 0.0318 * 6.4**2)
    m["limit_voc"][j] = (
        m["emission"][j, "voc"] + evaporated <= data.most_emissions["voc"]
    )
    profit = solve(model)
    assert REFERENCES[name].matches(profit)
    compute_profit(data, m, check_voc=False)


def test_emissions():
    """The formulas are also right outside of all ranges: each feed is one product."""
    data = load("epa1")
    middle = {"oxygen": 2, "sulfur": 200, "rvp": 8, "e200": 50, "e300": 82}
    middle |= {"aromatics": 25, "benzene": 1, "olefins": 10}
    middle |= {"mtbe": 1, "etbe": 0.5, "ethanol": 0.7}
    changes = [
        {},
        {"sulfur": 5, "e200": 25, "e300": 68, "aromatics": 5, "olefins": 2},
        {"sulfur": 480, "e200": 70, "e300": 90, "aromatics": 14, "olefins": 24},
        {"e300": 97, "aromatics": 30, "rvp": 7},
        {"e300": 70, "aromatics": 49, "rvp": 9.5},
        {"e300": 88, "aromatics": 8},
        {"e300": 85, "aromatics": 40, "mtbe": 3},
    ]
    qualities = pd.DataFrame([middle | change for change in changes])
    feeds = qualities.index = [f"feed_{n}" for n in range(len(changes))]
    products = [f"product_{n}" for n in range(len(changes))]
    test = Data(
        feeds=pd.DataFrame({"cost": 1, "least": 0, "most": 10}, index=feeds),
        feed_quality=qualities[data.feed_quality.columns],
        pools=pd.Series({"pool_1": 100}),
        products=pd.DataFrame({"price": 2, "least": 10, "most": 10}, index=products),
        limits=pd.DataFrame(
            {"least": 0, "most": 1000},
            index=pd.MultiIndex.from_product([products, data.feed_quality.columns]),
        ),
        pipes=pd.DataFrame(
            [("feed_0", "pool_1"), *zip(feeds, products, strict=True)],
            columns=["feed", "to"],
        ),
        most_emissions={"voc": 1e5, "nox": 1e5, "toxic": 1e5},
        coefficients=data.coefficients,
        base=data.base,
    )
    model = build_model(test)
    assert solve(model, starts=1) == pytest.approx(10 * len(changes))
    found = model.container["emission"].pivot()
    limits = {
        key: model.container[f"limit_{key}"].records.set_index("j")["level"]
        for key in ("voc", "toxic")
    }
    for feed, name in zip(feeds, products, strict=True):
        expected = compute_emissions(test, qualities.loc[feed])
        for pollutant, value in expected.items():
            assert found.loc[name, pollutant] == pytest.approx(value, rel=1e-5)
        voc, benzene = compute_evaporation(qualities.loc[feed])
        toxic = sum(x for key, x in expected.items() if key not in ("voc", "nox"))
        toxic += benzene + 0.003355 * expected["voc"]
        assert limits["toxic"][name] == pytest.approx(toxic, rel=1e-5)
        # GAMS moves the constant to the other side.
        total = expected["voc"] + voc - 1226.9
        assert limits["voc"][name] == pytest.approx(total, rel=1e-5)


def test_base_fuel():
    """The coefficients give the base emissions for the base fuel of the EPA."""
    fuel = {"oxygen": 0, "sulfur": 339, "rvp": 8.7, "e200": 41, "e300": 83}
    fuel |= {"aromatics": 32, "benzene": 1.53, "olefins": 9.2}
    fuel |= {"mtbe": 0, "etbe": 0, "ethanol": 0}
    found = compute_emissions(load("epa1"), pd.Series(fuel))
    expected = {"voc": 907, "nox": 1340, "benzene": 53.54, "formaldehyde": 9.7}
    expected |= {"acetaldehyde": 4.44, "butadiene": 9.38}
    assert found == pytest.approx(expected, rel=1e-3)


def test_least_feed():
    """The model uses at least the given amount of a feed that it doesn't want."""
    data = load("epa1")
    data.feeds.loc["feed_2", "least"] = 10
    model = build_model(data)
    profit = solve(model, starts=5)
    assert 0 < profit < OUR_VALUES["epa1"] - 0.1
    assert compute_profit(data, model.container) == pytest.approx(profit, abs=0.05)


@pytest.mark.parametrize("name", ["epa1", "epa3"])
def test_missing_case(name):
    """The model leaves out one case of the EPA, and no mix of the feeds gets there.

    It is for more than 37% aromatics (79.75 + 0.385 * 37.01 = 94) with more than 94%
    e300. The best mix for a high e300 has at most two feeds.
    """
    feeds = load(name).feed_quality[["aromatics", "e300"]].to_numpy()
    best = 0
    for (a1, e1), (a2, e2) in product(feeds, feeds):
        if a1 >= 37 > a2:
            x = (37 - a2) / (a1 - a2)
            best = max(best, x * e1 + (1 - x) * e2, e1)
    assert 0 < best < 94
