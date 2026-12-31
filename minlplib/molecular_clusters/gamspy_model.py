"""Molecular clusters: place atoms so that their total energy is as low as possible."""

import sys

import gamspy as gp
import numpy as np

SIZE = 5  # largest coordinate, as in MINLPLib
STEEPNESS = 3  # of the Morse energy


def build_model(atoms: int, energy: str) -> gp.Model:
    """Build the model for the energy "lennard-jones" or "morse"."""
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=range(1, atoms + 1), description="atoms")
    j = gp.Alias(m, "j", i)
    axis = gp.Set(m, "axis", records=["x", "y", "z"], description="coordinates")
    pair = gp.Set(m, "pair", domain=[i, j], description="pairs of atoms")
    pair[i, j] = i.val < j.val

    # Variables
    place = gp.Variable(m, "place", domain=[i, axis], description="of the atom")
    place.lo[i, axis] = -SIZE
    place.up[i, axis] = SIZE
    # The energy doesn't change if all atoms move or turn together. So the first atom is
    # in the origin, the second one on the x-axis and the third one in the xy-plane.
    place.fx["1", axis] = 0
    place.fx["2", axis].where[~axis.sameAs("x")] = 0
    if atoms > 2:
        place.fx["3", "z"] = 0
    distance = gp.Variable(m, "distance", domain=[i, j], description="of two atoms")
    distance.lo[pair] = 0.1

    # Equations
    measure = gp.Equation(m, "measure", domain=[i, j], description="the distance")
    measure[pair[i, j]] = gp.math.sqr(distance[i, j]) == gp.Sum(
        axis, gp.math.sqr(place[i, axis] - place[j, axis])
    )

    # Objective: each pair has its least energy of -1 at a distance of 1
    if energy == "lennard-jones":
        pair_energy = distance[i, j] ** -12 - 2 * distance[i, j] ** -6
    else:
        repulsion = gp.math.exp(STEEPNESS * (1 - distance[i, j]))
        pair_energy = gp.math.sqr(1 - repulsion) - 1
    return gp.Model(
        m,
        "molecular_clusters",
        equations=[measure],
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(pair[i, j], pair_energy),
    )


def solve(model: gp.Model, tries: int = 100, seed: int = 1) -> list[float]:
    """Start from random places, end in the best solution and return all energies."""
    m = model.container
    place, distance = m["place"], m["distance"]
    i, axis = place.domain
    start = gp.Parameter(m, "start", domain=[i, axis], description="random places")
    random = np.random.default_rng(seed)

    energies, best = [], None
    for _ in range(tries):
        start.setRecords(random.uniform(-1.5, 1.5, start.shape))
        place.l[i, axis] = start[i, axis]
        distance.l[...] = 1
        model.solve()
        solved = model.status == gp.ModelStatus.OptimalLocal
        energies.append(model.objective_value if solved else float("inf"))
        if solved and energies[-1] == min(energies):
            best = place.records.copy(), distance.records.copy()
    if best:
        # Solve once more from the best solution, so that the model ends there.
        place.setRecords(best[0])
        distance.setRecords(best[1])
        model.solve()
    return energies


def main() -> None:
    atoms = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    model = build_model(atoms, sys.argv[2] if len(sys.argv) > 2 else "lennard-jones")
    solve(model)

    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Energy: {model.objective_value:.6f}")
    print(model.container["place"].pivot().to_string(float_format="{:.4f}".format))


if __name__ == "__main__":
    main()
