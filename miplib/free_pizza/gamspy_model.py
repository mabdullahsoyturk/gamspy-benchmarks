"""Decide which pizzas to pay for and which ones are free with a voucher."""

import sys

import gamspy as gp
import numpy as np

from miplib.free_pizza.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    types = [f"v{number}" for number in range(1, len(data.types) + 1)]

    # Sets
    p = gp.Set(
        m,
        "p",
        records=range(1, len(data.prices) + 1),
        description="pizzas, the most expensive one first",
    )
    q = gp.Alias(m, "q", p)
    v = gp.Set(
        m,
        "v",
        records=types,
        description="types of vouchers",
    )

    # Parameters
    price = gp.Parameter(
        m,
        "price",
        domain=p,
        records=list(zip(p.toList(), sorted(data.prices, reverse=True), strict=True)),
    )
    number = gp.Parameter(
        m,
        "number",
        domain=v,
        records=list(zip(types, data.types.values(), strict=True)),
        description="number of vouchers",
    )
    to_buy = gp.Parameter(
        m,
        "to_buy",
        domain=v,
        records=[(name, buy) for name, (buy, _) in zip(types, data.types, strict=True)],
        description="paid pizzas that a voucher needs",
    )
    to_get = gp.Parameter(
        m,
        "to_get",
        domain=v,
        records=[
            (name, free) for name, (_, free) in zip(types, data.types, strict=True)
        ],
        description="pizzas that are free with it",
    )

    # Variables
    is_free = gp.Variable(
        m, "is_free", type="binary", domain=p, description="1 if the pizza is free"
    )
    ready = gp.Variable(
        m,
        "ready",
        type="integer",
        domain=[v, p],
        description="vouchers that have all their paid pizzas up to here",
    )
    ready.up[v, p] = number[v]

    # Equations
    stays = gp.Equation(m, "stays", domain=[v, p], description="ready vouchers stay so")
    stays[v, p].where[gp.Ord(p) > 1] = ready[v, p] >= ready[v, p.lag(1)]
    free_so_far = gp.Sum(q.where[gp.Ord(q) <= gp.Ord(p)], is_free[q])
    enough_paid = gp.Equation(
        m, "enough_paid", domain=p, description="paid pizzas for the ready vouchers"
    )
    enough_paid[p] = gp.Sum(v, to_buy[v] * ready[v, p]) <= gp.Ord(p) - free_so_far
    enough_free = gp.Equation(
        m, "enough_free", domain=p, description="ready vouchers for the free pizzas"
    )
    enough_free[p] = free_so_far <= gp.Sum(v, to_get[v] * ready[v, p])

    return gp.Model(
        m,
        "free_pizza",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(p, price[p] * (1 - is_free[p])),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_vouchers(model: gp.Model, data: Data) -> list[tuple[list[int], list[int]]]:
    """Return the prices of the paid and the free pizzas of each voucher."""
    m = model.container
    is_free = m["is_free"].toDense() > 0.5
    ready = m["ready"].toDense().round().astype(int)
    # Vouchers that are ready first get their pizzas first.
    vouchers = [
        voucher
        for new in np.diff(ready, axis=1, prepend=0).T
        for voucher, number in zip(data.types, new, strict=True)
        for _ in range(number)
    ]
    prices = np.array(sorted(data.prices, reverse=True))
    paid, free = prices[~is_free].tolist(), prices[is_free].tolist()
    buys = np.cumsum([0, *(buy for buy, _ in vouchers)])
    gets = np.cumsum([0, *(get for _, get in vouchers)])
    return [
        (paid[buy : buy + to_buy], free[get : get + to_get])
        for (to_buy, to_get), buy, get in zip(vouchers, buys, gets, strict=False)
    ]


def main(name: str = "pizza6") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Price: {model.objective_value:,.0f} instead of {sum(data.prices):,}")
    print(f"Lower bound: {model.objective_estimation:,.0f}")
    for number, (paid, free) in enumerate(get_vouchers(model, data), start=1):
        if free:
            print(f"Voucher {number}: pay for {paid} and get {free} for free")


if __name__ == "__main__":
    main(*sys.argv[1:])
