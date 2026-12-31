"""Pooling with emission limits: mix gasoline that is sold with limits on emissions.

Feeds flow through pools or directly into the products. The emissions follow from the
qualities of a product, with the formulas of the EPA (USA) for the summer.
"""

import sys

import gamspy as gp

from minlplib.emission_pooling.data_loader import Data, load

# Vapor pressure (rvp) mixes linearly after this power.
RVP_POWER = 1.25
# Share of the evaporated organic compounds that is toxic
TOXIC_VOC = 0.003355


def clip(x, least: float, most: float):
    return gp.math.Min(gp.math.Max(x, least), most)


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.feeds.index, description="feeds")
    l = gp.Set(m, "l", records=data.pools.index, description="pools")  # noqa: E741
    j = gp.Set(m, "j", records=data.products.index, description="products")
    k = gp.Set(m, "k", records=data.feed_quality.columns, description="qualities")
    pollutant = gp.Set(m, "pollutant", records=data.base.index)
    toxic = gp.Set(
        m,
        "toxic",
        domain=pollutant,
        records=[name for name in data.base.index if name not in ("voc", "nox")],
    )
    e = gp.Set(m, "e", records=["normal", "higher"], description="types of cars")
    factor = gp.Set(
        m,
        "factor",
        records=data.coefficients.index.unique("factor"),
        description="qualities, clipped to a range or squared",
    )
    pipes = data.pipes
    to_pool = pipes[pipes["to"].isin(data.pools.index)]
    to_product = pipes[pipes["to"].isin(data.products.index)]
    il = gp.Set(m, "il", domain=[i, l], records=to_pool)
    ij = gp.Set(m, "ij", domain=[i, j], records=to_product)

    # Parameters
    cost, least_feed, most_feed = (
        gp.Parameter(m, f"feed_{name}", domain=i, records=data.feeds[name])
        for name in ("cost", "least", "most")
    )
    price, least_product, most_product = (
        gp.Parameter(m, f"product_{name}", domain=j, records=data.products[name])
        for name in ("price", "least", "most")
    )
    size = gp.Parameter(m, "size", domain=l, records=data.pools)
    feed_quality = gp.Parameter(
        m, "feed_quality", domain=[i, k], records=data.feed_quality.stack()
    )
    least_quality, most_quality = (
        gp.Parameter(m, f"quality_{name}", domain=[j, k], records=data.limits[name])
        for name in ("least", "most")
    )
    coefficient = gp.Parameter(
        m,
        "coefficient",
        domain=[pollutant, factor, e],
        records=data.coefficients.stack(),
    )
    base = gp.Parameter(m, "base", domain=pollutant, records=data.base["amount"])
    cars = gp.Parameter(
        m,
        "cars",
        domain=[pollutant, e],
        records=data.base[["normal", "higher"]].stack(),
        description="share of each type of cars",
    )

    # Variables
    share = gp.Variable(m, "share", type="positive", domain=[i, l])
    share.up[il] = 1
    flow = gp.Variable(m, "flow", type="positive", domain=[l, j])
    flow.up[l, j] = gp.math.Min(size[l], most_product[j])
    direct = gp.Variable(m, "direct", type="positive", domain=[i, j])
    direct.up[ij[i, j]] = gp.math.Min(most_feed[i], most_product[j])
    amount = gp.Variable(m, "amount", type="positive", domain=j)
    amount.lo[j] = least_product[j]
    amount.up[j] = most_product[j]
    quality = gp.Variable(m, "quality", domain=[j, k])
    quality.lo[j, k] = least_quality[j, k]
    quality.up[j, k] = most_quality[j, k]
    level = gp.Variable(m, "level", domain=[j, factor])
    emission = gp.Variable(m, "emission", type="positive", domain=[j, pollutant])

    # Equations: pooling
    all_shares = gp.Equation(m, "all_shares", domain=l)
    all_shares[l] = gp.Sum(il[i, l], share[i, l]) == 1
    used = gp.Sum(gp.Domain(l, j).where[il[i, l]], share[i, l] * flow[l, j])
    used += gp.Sum(ij[i, j], direct[i, j])
    enough_feed = gp.Equation(m, "enough_feed", domain=i)
    enough_feed[i] = used <= most_feed[i]
    use_feed = gp.Equation(m, "use_feed", domain=i)
    use_feed[i].where[least_feed[i] > 0] = used >= least_feed[i]
    pool_size = gp.Equation(m, "pool_size", domain=l)
    pool_size[l] = gp.Sum(j, flow[l, j]) <= size[l]
    make = gp.Equation(m, "make", domain=j)
    make[j] = amount[j] == gp.Sum(l, flow[l, j]) + gp.Sum(ij[i, j], direct[i, j])

    # The vapor pressure doesn't mix linearly
    rvp = k.sameAs("rvp")
    feed_value = gp.Parameter(m, "feed_value", domain=[i, k])
    feed_value[i, k] = feed_quality[i, k]
    feed_value[i, "rvp"] = feed_quality[i, "rvp"] ** RVP_POWER
    value = quality[j, k].where[~rvp]
    value += gp.math.rpower(quality[j, k], RVP_POWER).where[rvp]
    mix = gp.Equation(m, "mix", domain=[j, k])
    mix[j, k] = amount[j] * value == (
        gp.Sum(il[i, l], feed_value[i, k] * share[i, l] * flow[l, j])
        + gp.Sum(ij[i, j], feed_value[i, k] * direct[i, j])
    )

    # Equations: factors. Outside a range, the formulas use the value at its end.
    sulfur, e200, e300, aromatics, olefins = (
        quality[j, name] for name in ("sulfur", "e200", "e300", "aromatics", "olefins")
    )
    most_e300 = clip(79.75 + 0.385 * aromatics, 79.75 + 3.85, 94)
    factors = {
        "constant": 1,
        "e200_voc": clip(e200, 33, 65.52),
        "e300_voc": gp.math.Min(gp.math.Max(e300, 72), most_e300),
        "aromatics_voc": clip(aromatics, 18, 46),
        "e300_capped": gp.math.Min(e300, 95),
        "aromatics_toxic": gp.math.Max(aromatics, 10),
        "sulfur_nox": clip(sulfur, 10, 450),
        "aromatics_nox": clip(aromatics, 18, 36.8),
        "olefins_nox": clip(olefins, 3.77, 19),
        "e200_voc_squared": level[j, "e200_voc"] ** 2,
        "e300_voc_squared": level[j, "e300_voc"] ** 2,
        "aromatics_e300": level[j, "aromatics_voc"] * level[j, "e300_voc"],
        "sulfur_nox_squared": level[j, "sulfur_nox"] ** 2,
        "aromatics_nox_squared": level[j, "aromatics_nox"] ** 2,
        "olefins_nox_squared": level[j, "olefins_nox"] ** 2,
    }
    for name, expression in factors.items():
        define = gp.Equation(m, f"define_{name}", domain=j)
        define[j] = level[j, name] == expression
    same = gp.Equation(m, "same", domain=[j, factor])
    same[j, factor].where[gp.Sum(k.where[k.sameAs(factor)], 1)] = level[
        j, factor
    ] == gp.Sum(k.where[k.sameAs(factor)], quality[j, k])

    # Equations: emissions. Outside the ranges, the slope at the end is added.
    def slope(pollutant: str, name: str, at: float):
        """Return the derivative of the exponent for one of the factors."""
        return (
            coefficient[pollutant, name, e]
            + 2 * at * (coefficient[pollutant, f"{name}_squared", e])
        )

    aromatics_outside = gp.math.Max(aromatics, 10) - clip(aromatics, 18, 46)
    # The EPA has one more case, for more than 94% e300 with more than 37% aromatics.
    # No mix of the feeds in our data gets there.
    e300_outside = gp.math.Min(e300, 72) - 72
    voc_slope = {
        "aromatics": coefficient["voc", "aromatics_voc", e]
        + coefficient["voc", "aromatics_e300", e] * level[j, "e300_voc"],
        "e300": slope("voc", "e300_voc", level[j, "e300_voc"])
        + coefficient["voc", "aromatics_e300", e] * level[j, "aromatics_voc"],
    }
    outside = {
        "voc": slope("voc", "e200_voc", 33) * (gp.math.Min(e200, 33) - 33)
        + voc_slope["aromatics"] * aromatics_outside
        + voc_slope["e300"] * e300_outside,
        "nox": slope("nox", "sulfur_nox", 10) * (gp.math.Min(sulfur, 10) - 10)
        + slope("nox", "sulfur_nox", 450) * (gp.math.Max(sulfur, 450) - 450)
        + slope("nox", "aromatics_nox", 18) * (clip(aromatics, 10, 18) - 18)
        + slope("nox", "olefins_nox", 19) * (gp.math.Max(olefins, 19) - 19),
    }
    exponent = gp.Sum(factor, coefficient[pollutant, factor, e] * level[j, factor])
    extra = gp.Number(1)
    for name, expression in outside.items():
        extra += expression.where[pollutant.sameAs(name)]
    emit = gp.Equation(m, "emit", domain=[j, pollutant])
    emit[j, pollutant] = emission[j, pollutant] == base[pollutant] * gp.Sum(
        e, cars[pollutant, e] * gp.math.exp(exponent) * extra
    )

    most = data.most_emissions
    pressure = quality[j, "rvp"]
    evaporated = 1000 * (1.2269 - 0.3534 * pressure + 0.0318 * pressure**2)
    limit_voc = gp.Equation(m, "limit_voc", domain=j)
    limit_voc[j] = emission[j, "voc"] + evaporated <= most["voc"]
    emission.up[j, "nox"] = most["nox"]
    evaporated_benzene = (
        10
        * quality[j, "benzene"]
        * (
            1.75021
            - 0.603184 * pressure
            + 0.0738116 * pressure**2
            - 0.00255327 * pressure**3
            + quality[j, "mtbe"]
            * (-0.0402619 + 0.0116427 * pressure - 0.0010494 * pressure**2)
        )
    )
    limit_toxic = gp.Equation(m, "limit_toxic", domain=j)
    limit_toxic[j] = (
        gp.Sum(toxic, emission[j, toxic])
        + evaporated_benzene
        + TOXIC_VOC * emission[j, "voc"]
        <= most["toxic"]
    )

    # Objective
    profit = gp.Sum(j, price[j] * amount[j]) - gp.Sum(i, cost[i] * used)
    return gp.Model(
        m,
        "emission_pooling",
        equations=m.getEquations(),
        problem=gp.Problem.DNLP,
        sense=gp.Sense.MAX,
        objective=profit,
    )


def solve(model: gp.Model, starts: int = 20) -> float:
    """Solve from random starts, because CONOPT only finds local solutions."""
    m = model.container
    best, levels = float("-inf"), {}
    for _ in range(starts):
        m["share"].l[m["il"]] = gp.math.uniform(0, 1)
        m["flow"].l[...] = m["flow"].up * gp.math.uniform(0, 1)
        m["direct"].l[m["ij"]] = gp.math.uniform(0, 100)
        for name in ("amount", "quality"):
            x = m[name]
            x.l[...] = x.lo + (x.up - x.lo) * gp.math.uniform(0, 1)
        model.solve(solver="CONOPT")
        good = model.status in (
            gp.ModelStatus.OptimalLocal,
            gp.ModelStatus.OptimalGlobal,
        )
        if good and model.objective_value > best:
            best = model.objective_value
            levels = {v.name: v.records for v in m.getVariables()}
    for name, records in levels.items():
        m[name].records = records
    return best


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "epa1"
    model = build_model(load(name))
    profit = solve(model)
    if profit == float("-inf"):
        sys.exit("No solution found")

    print(f"Profit: {profit:,.2f}")
    m = model.container
    print(m["amount"].records[["j", "level"]].to_string(index=False))
    print(m["quality"].pivot().round(3).to_string())


if __name__ == "__main__":
    main()
