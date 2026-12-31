"""Pooling: raw materials that are mixed in pools and blended into products."""

import sys

import gamspy as gp
import numpy as np
from gamspy.exceptions import GamspyException

from minlplib.pooling.data_loader import Data, load

STARTS = 100


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.materials.index, description="raw materials")
    p = gp.Set(m, "p", records=data.pools.index, description="pools")
    j = gp.Set(m, "j", records=data.products.index, description="products")
    k = gp.Set(m, "k", records=data.material_qualities.columns, description="qualities")
    into_pool = gp.Set(
        m,
        "into_pool",
        domain=[i, p],
        records=data.material_to_pool,
        description="materials that can go into a pool",
    )
    from_pool = gp.Set(
        m,
        "from_pool",
        domain=[p, j],
        records=list(data.pool_to_product.index),
        description="products that a pool can go into",
    )
    direct = gp.Set(
        m,
        "direct",
        domain=[i, j],
        records=list(data.material_to_product.index),
        description="products that a material can go into without a pool",
    )

    # Parameters
    def parameter(name: str, domain: list, records, description: str) -> gp.Parameter:
        return gp.Parameter(
            m,
            name,
            domain=domain,
            records=records,
            uels_on_axes=True,
            description=description,
        )

    material_price = parameter(
        "material_price", [i], data.materials["price"], "price of a raw material"
    )
    product_price = parameter(
        "product_price", [j], data.products["price"], "price of a product"
    )
    available = parameter(
        "available", [i], data.materials["most"], "largest amount of a material"
    )
    least = parameter("least", [j], data.products["least"], "least amount to make")
    demand = parameter("demand", [j], data.products["most"], "most that can be sold")
    size = parameter("size", [p], data.pools, "size of a pool")
    quality = parameter(
        "quality", [i, k], data.material_qualities, "quality of a raw material"
    )
    highest = parameter(
        "highest", [j, k], data.highest_qualities, "largest allowed quality"
    )
    lowest = parameter(
        "lowest", [j, k], data.lowest_qualities, "smallest allowed quality"
    )
    pool_limit = parameter(
        "pool_limit", [p, j], data.pool_to_product, "largest flow from a pool"
    )
    direct_limit = parameter(
        "direct_limit", [i, j], data.material_to_product, "largest direct flow"
    )

    # Variables
    share = gp.Variable(
        m, "share", type="positive", domain=[i, p], description="part of a pool"
    )
    share.up[i, p] = gp.Number(1).where[into_pool[i, p]]
    flow = gp.Variable(
        m, "flow", type="positive", domain=[p, j], description="from pool to product"
    )
    flow.up[p, j] = pool_limit[p, j]
    straight = gp.Variable(
        m,
        "straight",
        type="positive",
        domain=[i, j],
        description="from material to product",
    )
    straight.up[i, j] = direct_limit[i, j]
    # Equations. Material i reaches product j through pool p with share * flow.
    routes = gp.Domain(i, p, j).where[into_pool[i, p] & from_pool[p, j]]
    mix = gp.Equation(m, "mix", domain=p, description="the parts of a pool add up to 1")
    mix[p] = gp.Sum(into_pool[i, p], share[i, p]) == 1

    supply = gp.Equation(m, "supply", domain=i, description="available material")
    supply[i] = (
        gp.Sum(
            gp.Domain(p, j).where[into_pool[i, p] & from_pool[p, j]],
            share[i, p] * flow[p, j],
        )
        + gp.Sum(direct[i, j], straight[i, j])
        <= available[i]
    )
    capacity = gp.Equation(m, "capacity", domain=p, description="size of a pool")
    capacity[p] = gp.Sum(from_pool[p, j], flow[p, j]) <= size[p]

    amount = gp.Sum(from_pool[p, j], flow[p, j]) + gp.Sum(direct[i, j], straight[i, j])
    sell_most = gp.Equation(m, "sell_most", domain=j, description="demand")
    sell_most[j] = amount <= demand[j]
    if data.products["least"].any():
        sell_least = gp.Equation(
            m, "sell_least", domain=j, description="least production"
        )
        sell_least[j].where[least[j] > 0] = amount >= least[j]

    content = gp.Sum(
        gp.Domain(i, p).where[into_pool[i, p] & from_pool[p, j]],
        quality[i, k] * share[i, p] * flow[p, j],
    ) + gp.Sum(direct[i, j], quality[i, k] * straight[i, j])
    not_above = gp.Equation(
        m, "not_above", domain=[j, k], description="a quality isn't too high"
    )
    not_above[j, k] = content <= highest[j, k] * amount
    if data.lowest_qualities.any(axis=None):
        not_below = gp.Equation(
            m, "not_below", domain=[j, k], description="a quality isn't too low"
        )
        not_below[j, k].where[lowest[j, k] > 0] = content >= lowest[j, k] * amount

    # Objective
    profit = gp.Sum(
        routes, (product_price[j] - material_price[i]) * share[i, p] * flow[p, j]
    ) + gp.Sum(direct[i, j], (product_price[j] - material_price[i]) * straight[i, j])

    return gp.Model(
        m,
        "pooling",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MAX,
        objective=profit,
    )


def choose_starts(data: Data, count: int) -> list[list[tuple[str, str]]]:
    """Choose a random material for each pool, always the same ones."""
    random = np.random.default_rng(0)
    starts = []
    for _ in range(count):
        start = []
        for pool in data.pools.index:
            choices = [link for link in data.material_to_pool if link[1] == pool]
            start.append(choices[random.integers(len(choices))])
        starts.append(start)
    return starts


def solve_from(data: Data, start: list[tuple[str, str]]) -> gp.Model | None:
    """Solve the model from one start. Return None if no optimum was found."""
    model = build_model(data)
    m = model.container
    share, into_pool, i, p = (m[name] for name in ("share", "into_pool", "i", "p"))
    only = gp.Set(
        m, "only", domain=[i, p], records=start, description="content of the pools"
    )
    try:
        # With one material in each pool, the problem is linear.
        share.fx[into_pool[i, p]] = gp.Number(1).where[only[i, p]]
        model.solve()

        # Go on from there with free pools.
        share.lo[into_pool[i, p]] = 0
        share.up[into_pool[i, p]] = 1
        model.solve()
    except GamspyException:  # the solver can fail from a bad start
        return None
    optimal = (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)
    return model if model.status in optimal else None


def solve(data: Data, starts: list[list[tuple[str, str]]]) -> gp.Model:
    """Solve the model from each start and return it with the best solution."""
    best = None
    for start in starts:
        model = solve_from(data, start)
        if model and (best is None or model.objective_value > best.objective_value):
            best = model
    if best is None:
        sys.exit("No optimal solution found")
    return best


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "haverly1"
    data = load(name)
    model = solve(data, choose_starts(data, STARTS))

    print(f"Profit: {model.objective_value:,.4f}")
    for variable in ("share", "flow", "straight"):
        used = model.container[variable].records
        used = used[used["level"] > 1e-6]
        print(f"\n{model.container[variable].description}")
        for start, end, level in used[used.columns[:3]].itertuples(index=False):
            print(f"{start} -> {end}: {level:.3f}")


if __name__ == "__main__":
    main()
