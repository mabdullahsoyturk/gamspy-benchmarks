"""Multi-commodity facility location: open warehouses and assign customers to them."""

import sys

import gamspy as gp

from minlplib.multi_commodity_facility_location.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    f = gp.Set(m, "f", records=data.supply.index, description="factories")
    w = gp.Set(m, "w", records=data.warehouses.index, description="warehouses")
    c = gp.Set(m, "c", records=data.demand.index, description="customers")
    p = gp.Set(m, "p", records=data.demand.columns, description="products")

    # Parameters
    supply = gp.Parameter(
        m,
        "supply",
        domain=[f, p],
        records=data.supply,
        uels_on_axes=True,
        description="amount that the factory can make",
    )
    demand = gp.Parameter(
        m,
        "demand",
        domain=[c, p],
        records=data.demand,
        uels_on_axes=True,
        description="amount that the customer needs",
    )
    shipping_cost = gp.Parameter(
        m,
        "shipping_cost",
        domain=[f, w, c, p],
        records=data.shipping_cost.stack(),
        description="cost for a unit",
    )

    def of_warehouse(column: str, description: str) -> gp.Parameter:
        return gp.Parameter(
            m,
            column,
            domain=w,
            records=data.warehouses[column],
            description=description,
        )

    fixed_cost = of_warehouse("fixed_cost", "cost to open it")
    handling_cost = of_warehouse("handling_cost", "cost that grows with the amount")
    least = of_warehouse("least", "least amount that goes through it")
    most = of_warehouse("most", "most amount that goes through it")

    # Variables
    is_open = gp.Variable(
        m, "is_open", type="binary", domain=w, description="1 if it is opened"
    )
    serve = gp.Variable(
        m,
        "serve",
        type="binary",
        domain=[w, c],
        description="1 if the warehouse serves the customer",
    )
    ship = gp.Variable(
        m, "ship", type="positive", domain=[f, w, c, p], description="amount"
    )
    handled = gp.Variable(
        m, "handled", type="positive", domain=w, description="amount of all products"
    )

    # Equations
    capacity = gp.Equation(m, "capacity", domain=[f, p], description="of a factory")
    capacity[f, p] = gp.Sum([w, c], ship[f, w, c, p]) <= supply[f, p]
    one_warehouse = gp.Equation(
        m, "one_warehouse", domain=c, description="one warehouse serves a customer"
    )
    one_warehouse[c] = gp.Sum(w, serve[w, c]) == 1
    meet = gp.Equation(
        m, "meet", domain=[w, c, p], description="it delivers what the customer needs"
    )
    meet[w, c, p] = gp.Sum(f, ship[f, w, c, p]) == demand[c, p] * serve[w, c]
    handle = gp.Equation(m, "handle", domain=w, description="definition of handled")
    handle[w] = handled[w] == gp.Sum([f, c, p], ship[f, w, c, p])
    enough = gp.Equation(m, "enough", domain=w, description="an open warehouse is used")
    enough[w] = handled[w] >= least[w] * is_open[w]
    only_open = gp.Equation(
        m, "only_open", domain=w, description="only open warehouses are used"
    )
    only_open[w] = handled[w] <= most[w] * is_open[w]

    # Objective
    cost = gp.Sum(
        w, fixed_cost[w] * is_open[w] + handling_cost[w] * handled[w] ** data.exponent
    ) + gp.Sum([f, w, c, p], shipping_cost[f, w, c, p] * ship[f, w, c, p])
    return gp.Model(
        m,
        "multi_commodity_facility_location",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MIN,
        objective=cost,
    )


def main() -> None:
    data = load(sys.argv[1] if len(sys.argv) > 1 else "fac3")
    model = build_model(data)
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status not in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:,.2f}")
    handled = model.container["handled"].toDict()
    for (warehouse, customer), used in model.container["serve"].toDict().items():
        if used > 0.5:
            print(f"{customer}: from {warehouse}")
    for warehouse, amount in handled.items():
        print(f"{warehouse} handles {amount:.1f}")


if __name__ == "__main__":
    main()
