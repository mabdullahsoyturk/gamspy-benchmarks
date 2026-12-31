"""Crystal structure: place atoms so that the computed X-ray data fit the measured data.

The measurement only gives the size of each reflection, but not its sign. We first
find the signs with a simple method, and then choose the places for these signs.
"""

import sys

import gamspy as gp
import numpy as np
import pandas as pd

from minlplib.crystal_structure.data_loader import Data, load


def find_signs(data: Data) -> pd.Series:
    """Guess the signs of the reflections, starting with +1 for all of them.

    The signs tell where the electrons are. Put the heaviest atoms on the best points,
    compute the signs again, and repeat this until nothing changes.
    """
    elements = data.elements.sort_values("electrons", ascending=False)
    atoms = np.repeat(elements["electrons"], elements["atoms"]).to_numpy()
    signs = pd.Series(1, data.amplitude.index)
    for _ in range(100):
        density = data.wave @ (signs * data.amplitude)
        points = density.sort_values(ascending=False, kind="stable").index[: len(atoms)]
        reflection = atoms @ data.wave.loc[points]
        new_signs = pd.Series(np.where(reflection < 0, -1, 1), signs.index)
        if new_signs.equals(signs):
            break
        signs = new_signs
    return signs


def build_model(data: Data, signs: pd.Series) -> gp.Model:
    m = gp.Container()

    # Sets
    j = gp.Set(m, "j", records=data.wave.index, description="grid points")
    k = gp.Set(m, "k", records=data.elements.index, description="elements")
    r = gp.Set(m, "r", records=data.amplitude.index, description="reflections")

    # Parameters
    electrons = gp.Parameter(
        m, "electrons", domain=k, records=data.elements["electrons"]
    )
    atoms = gp.Parameter(m, "atoms", domain=k, records=data.elements["atoms"])
    amplitude = gp.Parameter(m, "amplitude", domain=r, records=data.amplitude)
    sign = gp.Parameter(m, "sign_", domain=r, records=signs)
    wave = gp.Parameter(m, "wave", domain=[j, r], records=data.wave, uels_on_axes=True)

    # Variables
    place = gp.Variable(
        m,
        "place",
        type="binary",
        domain=[j, k],
        description="1 if an atom of the element is at the point",
    )
    error = gp.Variable(m, "error", type="positive", domain=r)

    # Equations
    one_atom = gp.Equation(m, "one_atom", domain=j, description="at each point")
    one_atom[j] = gp.Sum(k, place[j, k]) <= 1
    all_atoms = gp.Equation(m, "all_atoms", domain=k)
    all_atoms[k] = gp.Sum(j, place[j, k]) <= atoms[k]
    computed = gp.Sum([j, k], electrons[k] * wave[j, r] * place[j, k])
    too_small = gp.Equation(m, "too_small", domain=r)
    too_small[r] = error[r] >= amplitude[r] - sign[r] * computed
    too_large = gp.Equation(m, "too_large", domain=r)
    too_large[r] = error[r] >= sign[r] * computed - amplitude[r]

    return gp.Model(
        m,
        "crystal_structure",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(r, error[r]) / float(data.amplitude.sum()),
    )


def solve(model: gp.Model, work: int = 6000) -> None:
    """Solve the model, and stop after this amount of work.

    CPLEX counts its own steps, so the result doesn't depend on the computer's speed.
    """
    model.solve(
        solver="CPLEX",
        options=gp.Options(threads=4),
        solver_options={"dettilim": work, "mipemphasis": 4},
    )


def main() -> None:
    data = load()
    model = build_model(data, find_signs(data))
    solve(model)

    if model.status not in (gp.ModelStatus.Integer, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Error: {model.objective_value:.4f} of the measured values")
    print(f"With these signs, it is at least {model.objective_estimation:.4f}")
    place = model.container["place"].toDict()
    for element in data.elements.index:
        points = [j for (j, k), used in place.items() if k == element and used > 0.5]
        print(f"{element} at the points {' '.join(points)}")


if __name__ == "__main__":
    main()
