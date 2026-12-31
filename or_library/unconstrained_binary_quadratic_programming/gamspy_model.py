"""Unconstrained binary quadratic programming: pick items with the best total value."""

import sys

import gamspy as gp

from or_library.unconstrained_binary_quadratic_programming.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.items, description="items")
    j = gp.Alias(m, "j", i)

    # Parameters
    value = gp.Parameter(
        m,
        "value",
        domain=[i, j],
        records=data.values,
        description="value of choosing both item i and item j",
    )

    # Variables
    choose = gp.Variable(
        m, "choose", type="binary", domain=i, description="1 if item i is chosen"
    )

    # Objective
    total_value = gp.Sum([i, j], value[i, j] * choose[i] * choose[j])

    return gp.Model(
        m,
        "binary_quadratic",
        problem="MIQCP",
        sense="max",
        objective=total_value,
    )


def get_chosen(model: gp.Model) -> list[int]:
    """Return the chosen items."""
    choose = model.container["choose"].records
    return choose.loc[choose["level"] > 0.5, "i"].astype(int).tolist()


def main(name: str = "bqp50-1") -> None:
    model = build_model(load(name))
    # The default solver for this type of model only finds local optima.
    # A zero gap makes CPLEX prove the exact optimum.
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: total value {model.objective_value:.0f}")
    print("Chosen items:", *get_chosen(model))


if __name__ == "__main__":
    main(*sys.argv[1:])
