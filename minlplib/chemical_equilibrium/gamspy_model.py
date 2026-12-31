"""Chemical equilibrium: find what a hot mixture of gases consists of."""

import sys

import gamspy as gp

from minlplib.chemical_equilibrium.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    c = gp.Set(m, "c", records=data.atoms.columns, description="compounds")
    d = gp.Alias(m, "d", c)
    e = gp.Set(m, "e", records=data.atoms.index, description="elements")

    # Parameters
    atoms = gp.Parameter(
        m,
        "atoms",
        domain=[e, c],
        records=data.atoms,
        uels_on_axes=True,
        description="atoms of element e in one molecule of compound c",
    )
    supply = gp.Parameter(
        m,
        "supply",
        domain=e,
        records=data.supply,
        description="moles of element e in the mixture",
    )
    free_energy = gp.Parameter(
        m,
        "free_energy",
        domain=c,
        records=data.free_energy,
        description="free energy of a mole of compound c",
    )

    # Variables
    amount = gp.Variable(
        m, "amount", domain=c, description="moles of compound c in the mixture"
    )
    amount.lo[c] = data.least_amount

    # Equations
    balance = gp.Equation(
        m, "balance", domain=e, description="all atoms of element e are in a compound"
    )
    balance[e] = gp.Sum(c, atoms[e, c] * amount[c]) == supply[e]

    # A compound has less free energy the lower its partial pressure is, which is the
    # total pressure times its fraction of the mixture.
    fraction = amount[c] / gp.Sum(d, amount[d])
    energy = gp.Sum(
        c,
        amount[c]
        * (free_energy[c] + gp.math.log(data.pressure) + gp.math.log(fraction)),
    )
    return gp.Model(
        m,
        "chemical_equilibrium",
        equations=[balance],
        problem="NLP",
        sense="min",
        objective=energy,
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    # The model is convex, so every local optimum is also a global one.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found: {model.status.name}")

    print(f"Free energy of the mixture: {model.objective_value:.6g}")
    for compound, moles in model.container["amount"].toDict().items():
        print(f"{compound}: {moles:.4f} moles")


if __name__ == "__main__":
    main()
