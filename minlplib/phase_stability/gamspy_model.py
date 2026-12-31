"""Phase stability: check if a liquid mixture splits into two layers."""

import sys

import gamspy as gp

from minlplib.phase_stability.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.potential.index, description="components")
    j = gp.Alias(m, "j", i)
    q = gp.Alias(m, "q", i)

    # Parameters
    potential = gp.Parameter(
        m,
        "potential",
        domain=i,
        records=data.potential,
        description="chemical potential in the mixture",
    )
    tau = gp.Parameter(
        m,
        "tau",
        domain=[i, j],
        records=data.tau,
        uels_on_axes=True,
        description="interaction of two components",
    )
    g = gp.Parameter(
        m,
        "g",
        domain=[i, j],
        records=data.interaction,
        uels_on_axes=True,
        description="exp(-alpha * tau)",
    )

    # Variables
    x = gp.Variable(m, "x", domain=i, description="mole fraction in the new phase")
    x.lo[i] = data.least_share
    x.up[i] = 1

    # Equations
    fractions = gp.Equation(m, "fractions", description="the fractions add up to 1")
    fractions[...] = gp.Sum(i, x[i]) == 1

    # Objective: free energy of the new phase, minus the energy of the same molecules in
    # the mixture
    interactions = gp.Sum(j, tau[j, i] * g[j, i] * x[j]) / gp.Sum(q, g[q, i] * x[q])
    distance = gp.Sum(i, x[i] * (gp.math.log(x[i]) + interactions - potential[i]))
    return gp.Model(
        m,
        "phase_stability",
        equations=[fractions],
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=distance,
    )


def solve(model: gp.Model) -> None:
    """Start once near each pure component, and keep the best solution."""
    m = model.container
    x = m["x"]
    i = x.domain[0]
    best, levels = float("inf"), None
    for component in i.toList():
        x.l[i] = 0.02 / (len(i) - 1)
        x.l[component] = 0.98
        model.solve()
        if model.status == gp.ModelStatus.OptimalLocal and model.objective_value < best:
            best, levels = model.objective_value, x.records[["i", "level"]]
    if levels is not None:
        found = gp.Parameter(m, "found", domain=i, records=levels)
        x.l[i] = found[i]
        model.solve()


def main() -> None:
    model = build_model(load(sys.argv[1] if len(sys.argv) > 1 else "ex6_1_4"))
    solve(model)

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Smallest distance: {model.objective_value:.6f}")
    print("The mixture " + ("splits" if model.objective_value < -1e-4 else "is stable"))
    for component, fraction in model.container["x"].toDict().items():
        print(f"{component}: {fraction:.2%} of the new phase")


if __name__ == "__main__":
    main()
