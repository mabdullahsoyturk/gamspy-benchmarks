"""Electrons on a sphere: find positions with the least potential energy."""

import sys

import gamspy as gp

from cops.electrons_on_a_sphere.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.start["electron"].unique(), description="electrons")
    j = gp.Alias(m, "j", alias_with=i)
    a = gp.Set(m, "a", records=data.start["axis"].unique(), description="axes x, y, z")

    # Variables
    position = gp.Variable(
        m,
        "position",
        domain=[i, a],
        records=data.start.rename(columns={"position": "level"}),
        description="coordinate of electron i on axis a",
    )

    # Equations
    on_sphere = gp.Equation(
        m,
        "on_sphere",
        domain=i,
        description="electron i is at distance 1 from the center",
    )
    on_sphere[i] = gp.Sum(a, gp.math.sqr(position[i, a])) == 1

    # Each pair of electrons adds 1 / distance to the energy.
    distance = gp.math.sqrt(gp.Sum(a, gp.math.sqr(position[i, a] - position[j, a])))
    energy = gp.Sum(gp.Domain(i, j).where[gp.Ord(i) < gp.Ord(j)], 1 / distance)
    return gp.Model(
        m,
        "electrons_on_a_sphere",
        equations=[on_sphere],
        problem="NLP",
        sense="min",
        objective=energy,
    )


def main(electrons: str = "50") -> None:
    model = build_model(load(electrons))
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {electrons} electrons: {model.status.name}")

    print(f"{electrons} electrons: potential energy {model.objective_value:.6g}")
    position = model.container["position"].toDense()
    for number, (x, y, z) in enumerate(position, start=1):
        print(f"Electron {number} at ({x:.4f}, {y:.4f}, {z:.4f})")


if __name__ == "__main__":
    main(*sys.argv[1:])
