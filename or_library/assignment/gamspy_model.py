"""Assignment: give every item its own target, at the lowest total cost."""

import sys

import gamspy as gp

from or_library.assignment.data_loader import Data, load


def build_model(data: Data, relax: bool = False) -> gp.Model:
    """Build the model. With relax=True, items can be split between targets."""
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.items, description="items")
    j = gp.Set(m, "j", records=data.items, description="targets, as many as items")
    allowed = gp.Set(
        m,
        "allowed",
        domain=[i, j],
        records=data.costs[["item", "target"]],
        description="item i can be assigned to target j",
    )

    # Parameters
    cost = gp.Parameter(
        m,
        "cost",
        domain=[i, j],
        records=data.costs,
        description="cost of assigning item i to target j",
    )

    # Variables
    assign = gp.Variable(
        m,
        "assign",
        type="binary",
        domain=[i, j],
        description="1 if item i is assigned to target j",
    )

    # Equations
    assign_item = gp.Equation(
        m, "assign_item", domain=i, description="every item gets one target"
    )
    assign_item[i] = gp.Sum(allowed[i, j], assign[i, j]) == 1

    use_target = gp.Equation(
        m, "use_target", domain=j, description="every target gets one item"
    )
    use_target[j] = gp.Sum(allowed[i, j], assign[i, j]) == 1

    return gp.Model(
        m,
        "assignment",
        equations=[assign_item, use_target],
        problem="RMIP" if relax else "MIP",
        sense="min",
        objective=gp.Sum(allowed[i, j], cost[i, j] * assign[i, j]),
    )


def get_assignment(model: gp.Model) -> dict[int, int]:
    """Return the target of each item."""
    assign = model.container["assign"].records
    chosen = assign[assign["level"] > 0.5]
    return dict(zip(chosen["i"].astype(int), chosen["j"].astype(int), strict=True))


def main(name: str = "assign100") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total cost {model.objective_value:g}")
    for item, target in get_assignment(model).items():
        print(f"Item {item} is assigned to target {target}")


if __name__ == "__main__":
    main(*sys.argv[1:])
