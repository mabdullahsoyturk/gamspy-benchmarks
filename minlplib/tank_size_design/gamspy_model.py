"""Tank size design: tanks and a production cycle for a plant with several products."""

import sys

import gamspy as gp

from minlplib.tank_size_design.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    first_product = data.products.index[0]

    # Sets
    p = gp.Set(m, "p", records=data.products.index, description="products")
    n = gp.Set(
        m, "n", records=range(1, data.campaigns + 1), description="campaigns of a cycle"
    )

    # Parameters
    def product_parameter(name: str, description: str) -> gp.Parameter:
        return gp.Parameter(
            m, name, domain=p, records=data.products[name], description=description
        )

    min_rate = product_parameter("min_rate", "least amount made in a day")
    max_rate = product_parameter("max_rate", "most amount made in a day")
    min_stock = product_parameter("min_stock", "least stock")
    max_stock = product_parameter("max_stock", "largest tank")
    min_run = product_parameter("min_run", "shortest production in days")
    max_run = product_parameter("max_run", "longest production in days")
    demand = product_parameter("demand", "demand per day")
    setup_time = product_parameter("setup_time", "days to prepare a campaign")
    storage_cost = product_parameter("storage_cost", "cost per ton and day")
    setup_cost = product_parameter("setup_cost", "cost to prepare a campaign")

    # Variables
    make = gp.Variable(
        m,
        "make",
        type="binary",
        domain=[p, n],
        description="1 if campaign n makes product p",
    )
    run = gp.Variable(
        m,
        "run",
        type="positive",
        domain=[p, n],
        description="days that campaign n makes product p",
    )
    amount = gp.Variable(
        m,
        "amount",
        type="positive",
        domain=[p, n],
        description="amount of product p made in campaign n",
    )
    stock = gp.Variable(
        m, "stock", domain=[p, n], description="stock when campaign n starts"
    )
    tank = gp.Variable(m, "tank", domain=p, description="size of the tank")
    duration = gp.Variable(
        m, "duration", domain=n, description="days of campaign n with its setup"
    )
    cycle = gp.Variable(m, "cycle", description="days of a cycle")
    stock.lo[p, n] = min_stock[p]
    tank.lo[p] = min_stock[p]
    tank.up[p] = max_stock[p]
    cycle.lo[...] = 1
    cycle.l[...] = 50
    # A cycle has no natural start. Let it start with the first product, when its stock
    # is lowest.
    make.fx[first_product, "1"] = 1
    stock.fx[first_product, "1"] = data.products.at[first_product, "min_stock"]

    # Equations
    one_product = gp.Equation(
        m, "one_product", domain=n, description="a campaign makes one product"
    )
    one_product[n] = gp.Sum(p, make[p, n]) == 1

    shortest_run = gp.Equation(
        m, "shortest_run", domain=[p, n], description="a campaign isn't too short"
    )
    shortest_run[p, n] = run[p, n] >= min_run[p] * make[p, n]
    longest_run = gp.Equation(
        m, "longest_run", domain=[p, n], description="only the chosen product is made"
    )
    longest_run[p, n] = run[p, n] <= max_run[p] * make[p, n]

    slowest = gp.Equation(
        m, "slowest", domain=[p, n], description="the plant can't run too slowly"
    )
    slowest[p, n] = amount[p, n] >= min_rate[p] * run[p, n]
    fastest = gp.Equation(
        m, "fastest", domain=[p, n], description="the plant can't run too fast"
    )
    fastest[p, n] = amount[p, n] <= max_rate[p] * run[p, n]

    campaign_time = gp.Equation(
        m, "campaign_time", domain=n, description="a campaign is a setup and a run"
    )
    campaign_time[n] = duration[n] == gp.Sum(p, setup_time[p] * make[p, n] + run[p, n])
    cycle_time = gp.Equation(m, "cycle_time", description="campaigns fill the cycle")
    cycle_time[...] = cycle == gp.Sum(n, duration[n])

    # The last campaign is followed by the first one of the next cycle.
    next_stock = stock[p, n.lead(1, "circular")]
    balance = gp.Equation(
        m, "balance", domain=[p, n], description="stock when the next campaign starts"
    )
    balance[p, n] = next_stock == stock[p, n] + amount[p, n] - demand[p] * duration[n]

    tank_size = gp.Equation(
        m, "tank_size", domain=[p, n], description="the stock fits into the tank"
    )
    tank_size[p, n] = stock[p, n] <= tank[p]

    tank_costs = data.tank_cost * gp.Sum(p, gp.math.sqrt(tank[p]))
    setup_costs = gp.Sum([p, n], setup_cost[p] * make[p, n])
    average_stock = (stock[p, n] + next_stock) / 2
    storage_costs = gp.Sum(
        [p, n], storage_cost[p] * (average_stock - min_stock[p]) * duration[n]
    )
    return gp.Model(
        m,
        "tank_size_design",
        equations=m.getEquations(),
        problem="MINLP",
        sense="min",
        objective=(tank_costs + (setup_costs + storage_costs) / cycle)
        / data.products["demand"].sum(),
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (
        gp.ModelStatus.Integer,
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.OptimalGlobal,
    ):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cost per ton: {model.objective_value:.6g}")
    print(f"Days of a cycle: {model.container['cycle'].toValue():.2f}")
    for product, size in model.container["tank"].toDict().items():
        print(f"Tank for {product}: {size:.1f} tons")
    run = model.container["run"].toDict()
    make = model.container["make"].toDict()
    for campaign, product in sorted((n, p) for (p, n) in make if make[p, n] > 0.5):
        print(f"Campaign {campaign}: {product} for {run[product, campaign]:.2f} days")


if __name__ == "__main__":
    main()
