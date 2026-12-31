"""Lot streaming: split products into sublots, and schedule them on machines."""

import sys

import gamspy as gp

from or_library.lot_streaming.data_loader import Data, load


def build_model(data: Data, separate: bool = False) -> gp.Model:
    """Build the model.

    With ``separate``, all sublots of a product must follow each other. Otherwise,
    sublots of other products can come between them.
    """
    m = gp.Container()
    position_count = len(data.products) * data.sublots

    # Sets
    p = gp.Set(
        m,
        "p",
        records=range(1, position_count + 1),
        description="positions in the order of all sublots",
    )
    j = gp.Set(m, "j", records=data.products["product"], description="products")
    k = gp.Set(m, "k", records=data.machines, description="machines, in order")

    # Parameters
    items = gp.Parameter(
        m,
        "items",
        domain=j,
        records=data.products,
        description="number of items of product j",
    )
    unit_time = gp.Parameter(
        m,
        "unit_time",
        domain=[j, k],
        records=data.times,
        description="time that one item of product j needs on machine k",
    )

    # Variables
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[j, p],
        description="1 if the sublot at position p is of product j",
    )
    size = gp.Variable(
        m,
        "size",
        type="positive",
        domain=[j, p],
        description="number of items of product j in the sublot at position p",
    )
    end = gp.Variable(
        m,
        "end",
        type="positive",
        domain=[p, k],
        description="time when the sublot at position p is finished on machine k",
    )
    makespan = gp.Variable(m, "makespan", description="time when everything is done")

    # Equations
    one_product = gp.Equation(m, "one_product", domain=p)
    one_product[p] = gp.Sum(j, assign[j, p]) == 1
    count_sublots = gp.Equation(m, "count_sublots", domain=j)
    count_sublots[j] = gp.Sum(p, assign[j, p]) == data.sublots
    split_items = gp.Equation(
        m, "split_items", domain=j, description="the sublots contain all items"
    )
    split_items[j] = gp.Sum(p, size[j, p]) == items[j]
    only_assigned = gp.Equation(
        m,
        "only_assigned",
        domain=[j, p],
        description="a sublot only contains items of its own product",
    )
    only_assigned[j, p] = size[j, p] <= items[j] * assign[j, p]

    # p - 1 is the position before p, and k - 1 the machine before k. For the first
    # position and the first machine, these terms are 0.
    time_needed = gp.Sum(j, unit_time[j, k] * size[j, p])
    after_previous_sublot = gp.Equation(
        m,
        "after_previous_sublot",
        domain=[p, k],
        description="a machine finishes the sublot before p, then the one at p",
    )
    after_previous_sublot[p, k] = end[p, k] >= end[p - 1, k] + time_needed
    after_previous_machine = gp.Equation(
        m,
        "after_previous_machine",
        domain=[p, k],
        description="a sublot is finished on machine k - 1, then on machine k",
    )
    after_previous_machine[p, k] = end[p, k] >= end[p, k - 1] + time_needed
    finish = gp.Equation(m, "finish", domain=[p, k])
    finish[p, k] = makespan >= end[p, k]
    equations = [
        one_product,
        count_sublots,
        split_items,
        only_assigned,
        after_previous_sublot,
        after_previous_machine,
        finish,
    ]

    if separate and data.sublots > 1:
        # With four sublots, the positions 1 to 4 have the same product, then 5 to 8.
        starts_product = (p.val - 1) % data.sublots == 0
        keep_together = gp.Equation(
            m,
            "keep_together",
            domain=[j, p],
            description="the sublot at p has the same product as the one before it",
        )
        keep_together[j, p].where[~starts_product] = assign[j, p] == assign[j, p - 1]
        equations.append(keep_together)

    return gp.Model(
        m,
        "lot_streaming",
        equations=equations,
        problem="MIP",
        sense="min",
        objective=makespan,
    )


def get_sublots(model: gp.Model) -> list[tuple[int, float]]:
    """Return the product and the number of items of each sublot, in order."""
    assign = model.container["assign"].toDict()
    size = model.container["size"].toDict()
    chosen = [(int(p), int(j)) for (j, p), level in assign.items() if level > 0.5]
    return [(j, size.get((str(j), str(p)), 0)) for p, j in sorted(chosen)]


def main(name: str = "LS_prob-2_3_1-4", version: str = "") -> None:
    if version not in ("", "separate"):
        sys.exit("The second argument can only be: separate")
    model = build_model(load(name), separate=version == "separate")
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: everything is done at {model.objective_value:.2f}")
    for product, size in get_sublots(model):
        print(f"{size:.2f} items of product {product}")


if __name__ == "__main__":
    main(*sys.argv[1:])
