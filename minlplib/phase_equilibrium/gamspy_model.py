"""Phase equilibrium: find how a liquid mixture splits into two layers."""

import sys

import gamspy as gp

from minlplib.phase_equilibrium.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.amount.index, description="components")
    j = gp.Alias(m, "j", i)
    q = gp.Alias(m, "q", i)
    k = gp.Set(m, "k", records=["layer-1", "layer-2"], description="phases")

    # Parameters
    amount = gp.Parameter(
        m, "amount", domain=i, records=data.amount, description="moles in the mixture"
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
    x = gp.Variable(m, "x", domain=[i, k], description="moles in the phase")
    x.lo[i, k] = data.least_amount
    x.up[i, k] = amount[i]

    # Equations
    balance = gp.Equation(
        m, "balance", domain=i, description="everything is in one of the phases"
    )
    balance[i] = gp.Sum(k, x[i, k]) == amount[i]

    # Objective: mixing makes the energy lower, and the interactions make it higher
    fraction = x[i, k] / gp.Sum(j, x[j, k])
    interactions = gp.Sum(j, tau[j, i] * g[j, i] * x[j, k]) / gp.Sum(
        q, g[q, i] * x[q, k]
    )
    energy = gp.Sum([i, k], x[i, k] * (gp.math.log(fraction) + interactions))
    return gp.Model(
        m,
        "phase_equilibrium",
        equations=[balance],
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=energy,
    )


def solve(model: gp.Model) -> None:
    """Try a start for each component, and keep the best solution.

    In a start, the second phase is almost only this component: it has half of it and 1%
    of the others. With the same share of each component in a phase, the solver would
    stop at once, because this is also a stationary point.
    """
    m = model.container
    x, amount = m["x"], m["amount"]
    i, k = x.domain
    best, levels = float("inf"), None
    for component in amount.domain[0].toList():
        x.l[i, "layer-2"] = 0.01 * amount[i]
        x.l[component, "layer-2"] = 0.5 * amount[component]
        x.l[i, "layer-1"] = amount[i] - x.l[i, "layer-2"]
        model.solve()
        if model.status == gp.ModelStatus.OptimalLocal and model.objective_value < best:
            best, levels = model.objective_value, x.records[["i", "k", "level"]]
    if levels is not None:
        found = gp.Parameter(m, "found", domain=[i, k], records=levels)
        x.l[i, k] = found[i, k]
        model.solve()


def main() -> None:
    model = build_model(load(sys.argv[1] if len(sys.argv) > 1 else "ex6_1_3"))
    solve(model)

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Free energy: {model.objective_value:.6f}")
    print(model.container["x"].pivot().to_string(float_format="{:.4f}".format))


if __name__ == "__main__":
    main()
