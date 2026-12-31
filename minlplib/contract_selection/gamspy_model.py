"""Contract selection: buy materials with contracts or on the market, and set prices.

The more of a product is sold, the less income another unit brings. So a tangent of
the income is never below it. We replace the curve by some tangents, solve the linear
model, add tangents at the new sales, and repeat until the tangents fit to the curve.
"""

import sys

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.contract_selection.data_loader import Data, load

# Contracts. The first two are for one period, and give a discount for large amounts.
DISCOUNT = {"price": (1.85, 1.45), "from": 20}  # the discount is for the rest
BULK = {"price": (1.8, 1.4), "from": 40}  # the discount is for the whole amount
# With a contract for some periods, the least amount must be bought for each of them.
FIXED = pd.DataFrame({"price": [2, 1.2, 1], "least": [5, 25, 30]}, [1, 2, 3])


def income(data: Data, sales: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the income from each product for these sales, and how fast it grows."""
    products = data.products
    if data.curve == "elasticity":
        power = 1 - 1 / products["elasticity"].to_numpy()
        factor = products["factor"].to_numpy()
        return factor * sales**power, factor * power * sales ** (power - 1)
    size = products["market_size"].to_numpy()
    shift = products["price_shift"].to_numpy()
    effect = products["price_effect"].to_numpy()
    price = (np.log((size - sales) / sales) - shift) / effect
    return price * sales, price - size / (size - sales) / effect


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    c = gp.Set(
        m, "c", records=data.recipes["chemical"].unique(), description="chemicals"
    )
    raw = gp.Set(
        m, "raw", domain=c, records=data.supply.index, description="can be bought"
    )
    sold = gp.Set(
        m, "sold", domain=c, records=data.products.index, description="products"
    )
    p = gp.Set(m, "p", records=data.capacity.index, description="processes")
    t = gp.Set(m, "t", records=data.supply.columns, description="periods")
    before = gp.Alias(m, "before", t)
    s = gp.Set(
        m,
        "s",
        records=data.price_error.columns,
        description="scenarios, equally likely",
    )
    n = gp.Set(m, "n", records=FIXED.index, description="periods of a contract")
    n2 = gp.Alias(m, "n2", n)
    tangent = gp.Set(m, "tangent", description="tangents of the income")

    # Parameters
    amount = gp.Parameter(
        m,
        "amount",
        domain=[p, c],
        records=data.recipes,
        description="used if the process runs at 1, or made if it is negative",
    )
    capacity = gp.Parameter(m, "capacity", domain=p, records=data.capacity)
    operating_cost = gp.Parameter(
        m,
        "operating_cost",
        domain=[p, t],
        records=data.operating_cost,
        uels_on_axes=True,
    )
    supply = gp.Parameter(
        m,
        "supply",
        domain=[c, t],
        records=data.supply,
        uels_on_axes=True,
        description="most that can be bought",
    )
    spot_price = gp.Parameter(
        m,
        "spot_price",
        domain=[c, t, s],
        records=data.spot_price,
        uels_on_axes=True,
        description="on the market",
    )
    price_error = gp.Parameter(
        m,
        "price_error",
        domain=[c, s],
        records=data.price_error,
        uels_on_axes=True,
        description="real selling price minus the expected one",
    )
    price_factor = gp.Parameter(
        m, "price_factor", domain=c, records=data.contract_price
    )
    amount_factor = gp.Parameter(
        m, "amount_factor", domain=c, records=data.contract_amount
    )
    stock_limit = gp.Parameter(m, "stock_limit", domain=c, records=data.stock_limit)
    fixed_price = gp.Parameter(m, "fixed_price", domain=n, records=FIXED["price"])
    fixed_least = gp.Parameter(m, "fixed_least", domain=n, records=FIXED["least"])
    most = gp.Parameter(
        m, "most", domain=c, description="that a contract can have for a period"
    )
    most[raw[c]] = gp.Smin(p.where[amount[p, c] != 0], capacity[p])
    slope = gp.Parameter(m, "slope", domain=[c, t, tangent])
    height = gp.Parameter(
        m, "height", domain=[c, t, tangent], description="of the tangent at 0"
    )

    # Variables: production and sales
    run = gp.Variable(
        m, "run", type="positive", domain=[p, t, s], description="of the main product"
    )
    run.up[p, t, s] = capacity[p]
    stock = gp.Variable(
        m,
        "stock",
        type="positive",
        domain=[c, t, s],
        description="at the end of the period",
    )
    stock.up[c, t, s] = stock_limit[c]
    stock.fx[c, t, s].where[t.first] = 0
    market = gp.Variable(
        m,
        "market",
        type="positive",
        domain=[c, t, s],
        description="amount bought without a contract",
    )
    sales = gp.Variable(m, "sales", domain=[c, t], description="amount")
    sales.lo[c, t] = data.least_sales
    if data.curve == "logit":
        # The price is only defined if the sales are smaller than the market.
        market_size = gp.Parameter(
            m, "market_size", domain=c, records=data.products["market_size"]
        )
        sales.up[sold[c], t] = 0.99 * market_size[c]
    earned = gp.Variable(
        m, "earned", domain=[c, t], description="with the expected selling price"
    )

    # Variables: contracts
    def choice(name: str, domain: list, description: str) -> gp.Variable:
        return gp.Variable(m, name, "binary", domain, description=description)

    def bought(name: str, domain: list, description: str) -> gp.Variable:
        return gp.Variable(m, name, "positive", domain, description=description)

    discount = choice("discount", [c, t], "1 for a contract with a discount")
    reach = choice("reach", [c, t], "1 if the amount is enough for the discount")
    first_part = bought("first_part", [c, t], "without the discount")
    rest = bought("rest", [c, t], "with the discount")
    small_bulk = choice("small_bulk", [c, t], "1 for a small amount in bulk")
    large_bulk = choice("large_bulk", [c, t], "1 for a large amount in bulk")
    small_amount = bought("small_amount", [c, t], "in bulk without the discount")
    large_amount = bought("large_amount", [c, t], "in bulk with the discount")
    fixed = choice("fixed", [c, t, n], "1 if a contract for n periods ends in t")
    fixed_amount = bought("fixed_amount", [c, t, n], "for all n periods together")
    possible = t.ord >= n.ord

    # Equations: production and sales
    contracts = (
        first_part[c, t]
        + rest[c, t]
        + small_amount[c, t]
        + large_amount[c, t]
        + gp.Sum(n.where[possible], fixed_amount[c, t, n])
    )
    balance = gp.Equation(m, "balance", domain=[c, t, s], description="of a chemical")
    balance[c, t, s] = (
        stock[c, t.lag(1), s] + (market[c, t, s] + contracts).where[raw[c]]
        == stock[c, t, s]
        + gp.Sum(p, amount[p, c] * run[p, t, s])
        + sales[c, t].where[sold[c]]
    )
    limit_supply = gp.Equation(m, "limit_supply", domain=[c, t, s])
    limit_supply[raw[c], t, s] = market[c, t, s] + contracts <= supply[c, t]
    below_tangent = gp.Equation(m, "below_tangent", domain=[c, t, tangent])
    below_tangent[sold[c], t, tangent] = (
        earned[c, t] <= slope[c, t, tangent] * sales[c, t] + height[c, t, tangent]
    )

    # Equations: contracts
    one_contract = gp.Equation(m, "one_contract", domain=[c, t])
    one_contract[raw[c], t] = (
        discount[c, t]
        + small_bulk[c, t]
        + large_bulk[c, t]
        + gp.Sum(n.where[possible], fixed[c, t, n])
        <= 1
    )
    threshold = DISCOUNT["from"] * amount_factor[c]
    first_high = gp.Equation(m, "first_high", domain=[c, t])
    first_high[raw[c], t] = first_part[c, t] <= threshold * discount[c, t]
    first_full = gp.Equation(
        m, "first_full", domain=[c, t], description="before the discount starts"
    )
    first_full[raw[c], t] = first_part[c, t] >= threshold * reach[c, t]
    rest_high = gp.Equation(m, "rest_high", domain=[c, t])
    rest_high[raw[c], t] = rest[c, t] <= most[c] * reach[c, t]
    threshold = BULK["from"] * amount_factor[c]
    small_high = gp.Equation(m, "small_high", domain=[c, t])
    small_high[raw[c], t] = small_amount[c, t] <= threshold * small_bulk[c, t]
    large_low = gp.Equation(m, "large_low", domain=[c, t])
    large_low[raw[c], t] = large_amount[c, t] >= threshold * large_bulk[c, t]
    large_high = gp.Equation(m, "large_high", domain=[c, t])
    large_high[raw[c], t] = large_amount[c, t] <= most[c] * large_bulk[c, t]
    fixed_low = gp.Equation(m, "fixed_low", domain=[c, t, n])
    fixed_low[raw[c], t, n].where[possible] = (
        fixed_amount[c, t, n]
        >= n.ord * fixed_least[n] * amount_factor[c] * fixed[c, t, n]
    )
    fixed_high = gp.Equation(m, "fixed_high", domain=[c, t, n])
    fixed_high[raw[c], t, n].where[possible] = (
        fixed_amount[c, t, n] <= n.ord * most[c] * fixed[c, t, n]
    )
    no_overlap = gp.Equation(
        m,
        "no_overlap",
        domain=[c, t, n, before, n2],
        description="no other contract ends during this one",
    )
    during = (before.ord < t.ord) & (before.ord > t.ord - n.ord)
    no_overlap[raw[c], t, n, before, n2].where[
        possible & during & (before.ord >= n2.ord)
    ] = fixed[c, t, n] + fixed[c, before, n2] <= 1

    # Objective: the average profit of all scenarios
    share = 1 / gp.Card(s)
    income_all = gp.Sum(
        [sold[c], t],
        earned[c, t] + share * gp.Sum(s, price_error[c, s]) * sales[c, t],
    )
    contract_cost = gp.Sum(
        [raw[c], t],
        price_factor[c]
        * (
            DISCOUNT["price"][0] * first_part[c, t]
            + DISCOUNT["price"][1] * rest[c, t]
            + BULK["price"][0] * small_amount[c, t]
            + BULK["price"][1] * large_amount[c, t]
            + gp.Sum(n.where[possible], fixed_price[n] * fixed_amount[c, t, n])
        ),
    )
    market_cost = gp.Sum([raw[c], t, s], share * spot_price[c, t, s] * market[c, t, s])
    run_cost = gp.Sum([p, t, s], share * operating_cost[p, t] * run[p, t, s])
    stock_cost = gp.Sum([c, t, s], share * data.stock_cost * stock[c, t, s])
    return gp.Model(
        m,
        "contract_selection",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=income_all - contract_cost - market_cost - run_cost - stock_cost,
    )


def solve(model: gp.Model, data: Data, rounds: int = 30) -> tuple[float, float]:
    """Add tangents until they fit, and return the profit and an upper bound."""
    m = model.container
    products, periods = data.products, data.supply.columns
    slopes = {}
    heights = {}

    def add_tangents(sales: np.ndarray) -> None:
        """Add one for each product (row) and period (column)."""
        number = len(slopes) // sales.size + 1
        for column, period in enumerate(periods):
            value, slope = income(data, sales[:, column])
            height = value - slope * sales[:, column]
            for row, product in enumerate(products.index):
                slopes[product, period, number] = slope[row]
                heights[product, period, number] = height[row]
        m["tangent"].setRecords(range(1, number + 1))
        m["slope"].setRecords(pd.Series(slopes))
        m["height"].setRecords(pd.Series(heights))

    shape = len(products), len(periods)
    for sales in np.geomspace(data.least_sales, 30, 12):
        add_tangents(np.full(shape, sales))
    for _ in range(rounds):
        options = gp.Options(relative_optimality_gap=1e-7, threads=4)
        model.solve(solver="CPLEX", options=options)
        if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
            raise RuntimeError(f"No solution found: {model.status.name}")
        table = m["sales"].pivot(value="level").loc[products.index, periods]
        sales = table.to_numpy()
        earned = m["earned"].pivot(value="level").loc[products.index, periods]
        real = np.column_stack([income(data, column)[0] for column in sales.T])
        too_much = (earned.to_numpy() - real).sum()
        bound = model.objective_estimation
        if too_much < 1e-7 * abs(bound):
            return model.objective_value - too_much, bound
        add_tangents(sales)
    raise RuntimeError(f"The tangents still don't fit after {rounds} rounds.")


def main() -> None:
    data = load(*sys.argv[1:])
    model = build_model(data)
    profit, bound = solve(model, data)

    print(f"Profit: {profit:.4f}, and it can't be more than {bound:.4f}")
    m = model.container
    choices = {
        "discount": "discount",
        "small_bulk": "bulk, small amount",
        "large_bulk": "bulk, large amount",
        "fixed": "fixed duration",
    }
    for name, contract in choices.items():
        for (material, period, *length), value in m[name].toDict().items():
            if value > 0.5:
                periods = f" for {length[0]} periods" if length else ""
                print(f"material {material}, period {period}: {contract}{periods}")


if __name__ == "__main__":
    main()
