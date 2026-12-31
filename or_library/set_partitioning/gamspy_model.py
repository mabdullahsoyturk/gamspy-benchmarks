"""Set partitioning: choose the cheapest columns that cover every row exactly once."""

import sys

import gamspy as gp

from common.set_covering import Instance
from or_library.set_partitioning.data_loader import load


def build_model(data: Instance, relax: bool = False) -> gp.Model:
    """Build the model. With relax=True, columns can be chosen fractionally."""
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.rows, description="rows")
    j = gp.Set(m, "j", records=data.costs["column"], description="columns")
    covers = gp.Set(
        m,
        "covers",
        domain=[i, j],
        records=data.covers,
        description="column j covers row i",
    )

    # Parameters
    cost = gp.Parameter(
        m, "cost", domain=j, records=data.costs, description="cost of column j"
    )

    # Variables
    choose = gp.Variable(
        m, "choose", type="binary", domain=j, description="1 if column j is chosen"
    )

    # Equations
    cover_once = gp.Equation(
        m, "cover_once", domain=i, description="exactly one chosen column covers row i"
    )
    cover_once[i] = gp.Sum(covers[i, j], choose[j]) == 1

    return gp.Model(
        m,
        "set_partitioning",
        equations=[cover_once],
        problem="RMIP" if relax else "MIP",
        sense="min",
        objective=gp.Sum(j, cost[j] * choose[j]),
    )


def main(name: str = "sppnw41") -> None:
    model = build_model(load(name))
    # A zero gap makes the solver prove the exact optimum.
    model.solve(options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    choose = model.container["choose"].records
    chosen = choose[choose["level"] > 0.5]["j"].tolist()
    print(f"{name}: total cost {model.objective_value:g}")
    print(f"Chosen columns: {', '.join(chosen)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
