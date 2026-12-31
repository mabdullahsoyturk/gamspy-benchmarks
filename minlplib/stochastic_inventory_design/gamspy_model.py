"""Supply chain design with stochastic inventory: open centers that serve retailers."""

import sys

import gamspy as gp

from minlplib.stochastic_inventory_design.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.retailers.index, description="retailers")
    j = gp.Set(m, "j", records=data.centers.index, description="distribution centers")

    # Parameters
    def of_center(name: str, description: str) -> gp.Parameter:
        records = data.centers[name]
        return gp.Parameter(m, name, domain=j, records=records, description=description)

    opening_cost = of_center("opening_cost", "in a year")
    order_cost = of_center("order_cost", "for each order")
    fixed_shipping = of_center("fixed_shipping", "cost for each order")
    unit_shipping = of_center("unit_shipping", "cost for each unit")
    demand = gp.Parameter(
        m, "demand", domain=i, records=data.retailers["demand"], description="on a day"
    )
    deviation = gp.Parameter(
        m,
        "deviation",
        domain=i,
        records=data.retailers["deviation"],
        description="standard deviation of the demand on a day",
    )
    distance_cost = gp.Parameter(
        m,
        "distance_cost",
        domain=[i, j],
        records=data.distance_cost,
        uels_on_axes=True,
        description="for each unit from the center to the retailer",
    )

    # Variables
    build = gp.Variable(
        m, "build", type="binary", domain=j, description="1 if the center is opened"
    )
    serve = gp.Variable(
        m,
        "serve",
        type="binary",
        domain=[i, j],
        description="1 if the center serves the retailer",
    )
    orders = gp.Variable(
        m, "orders", type="positive", domain=j, description="in a year"
    )
    working_stock = gp.Variable(
        m,
        "working_stock",
        type="positive",
        domain=j,
        description="average stock, without the safety stock",
    )
    spread = gp.Variable(
        m,
        "spread",
        type="positive",
        domain=j,
        description="standard deviation of the demand in the lead time",
    )

    # Equations
    serve_once = gp.Equation(m, "serve_once", domain=i)
    serve_once[i] = gp.Sum(j, serve[i, j]) == 1
    need_center = gp.Equation(
        m, "need_center", domain=[i, j], description="only an open center can serve"
    )
    need_center[i, j] = serve[i, j] <= build[j]
    order_once = gp.Equation(
        m, "order_once", domain=j, description="an open center orders at least once"
    )
    order_once[j] = orders[j] >= build[j]

    # The variable serve is 0 or 1, so its square is the same. With the square, the
    # solver sees that these two constraints are convex.
    served = gp.math.sqr(serve[i, j])
    set_stock = gp.Equation(
        m, "set_stock", domain=j, description="half of an order on average"
    )
    set_stock[j] = 2 * orders[j] * working_stock[j] >= gp.Sum(
        i, data.days * demand[i] * served
    )
    set_spread = gp.Equation(
        m, "set_spread", domain=j, description="the variances add up"
    )
    set_spread[j] = gp.math.sqr(spread[j]) >= gp.Sum(
        i, data.lead_time * gp.math.sqr(deviation[i]) * served
    )

    # Objective
    opening = gp.Sum(j, opening_cost[j] * build[j])
    ordering = gp.Sum(j, order_cost[j] * orders[j])
    transport = gp.Sum(j, fixed_shipping[j] * orders[j]) + gp.Sum(
        [i, j],
        (unit_shipping[j] + distance_cost[i, j]) * data.days * demand[i] * serve[i, j],
    )
    inventory = data.holding_cost * gp.Sum(
        j, working_stock[j] + data.service * spread[j]
    )
    return gp.Model(
        m,
        "stochastic_inventory_design",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=opening
        + ordering
        + data.transport_weight * transport
        + data.inventory_weight * inventory,
    )


def solve(model: gp.Model) -> None:
    model.solve(
        solver="CPLEX",
        options=gp.Options(relative_optimality_gap=0),
        solver_options={"barqcpepcomp": 1e-10},
    )


def main() -> None:
    model = build_model(load())
    solve(model)

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No optimal solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:.2f}")
    m = model.container
    orders = m["orders"].toDict()
    for center, value in m["build"].toDict().items():
        if value > 0.5:
            served = [
                i
                for (i, j), y in m["serve"].toDict().items()
                if j == center and y > 0.5
            ]
            print(f"center {center}: serves {', '.join(served)}")
            print(f"  orders {orders[center]:.1f} times a year")


if __name__ == "__main__":
    main()
