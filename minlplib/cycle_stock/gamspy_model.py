"""Cycle stock: how often to order each item when only a few orders are possible."""

import sys

import gamspy as gp

from minlplib.cycle_stock.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=range(1, len(data.demand) + 1), description="items")
    n = gp.Set(m, "n", records=data.orders, description="possible numbers of orders")

    # Parameters
    demand = gp.Parameter(
        m,
        "demand",
        domain=i,
        records=list(enumerate(data.demand, start=1)),
        description="value of the demand in a year",
    )

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[i, n],
        description="1 if item i is ordered n times",
    )

    # Equations
    one_number = gp.Equation(
        m, "one_number", domain=i, description="each item has one number of orders"
    )
    one_number[i] = gp.Sum(n, choose[i, n]) == 1

    few_orders = gp.Equation(m, "few_orders", description="there are only a few orders")
    few_orders[...] = (
        gp.Sum([i, n], n.val * choose[i, n]) <= data.years * data.orders_per_year
    )

    # The stock falls from a full order to nothing, so on average it is half an order.
    order_value = data.years * demand[i] / n.val
    return gp.Model(
        m,
        "cycle_stock",
        equations=m.getEquations(),
        problem="MIP",
        sense="min",
        objective=gp.Sum([i, n], order_value / 2 * choose[i, n]),
    )


def solve(model: gp.Model) -> None:
    model.solve(solver="cplex", options=gp.Options(relative_optimality_gap=0))


def main() -> None:
    data = load()
    model = build_model(data)
    solve(model)

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No optimum found: {model.status.name}")

    print(f"Average value of the stock: {model.objective_value:,.2f}")
    chosen = [n for (_, n), x in model.container["choose"].toDict().items() if x > 0.5]
    for orders in data.orders:
        print(f"Items that are ordered {orders} times: {chosen.count(str(orders))}")


if __name__ == "__main__":
    main()
