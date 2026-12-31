"""Tetrahedral mesh smoothing: move the points of a mesh to improve its elements."""

import sys

import gamspy as gp

from cops.tetrahedral_mesh_smoothing.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    p = gp.Set(m, "p", records=range(len(data.position)), description="points")
    q = gp.Alias(m, "q", alias_with=p)
    r = gp.Alias(m, "r", alias_with=p)
    t = gp.Set(m, "t", records=range(len(data.corners)), description="tetrahedra")
    a = gp.Set(m, "a", records=["x", "y", "z"], description="axes")
    edge = gp.Set(
        m,
        "edge",
        domain=[t, p, q],
        records=data.edges,
        description="edges of tetrahedron t, between p and q",
    )
    face = gp.Set(
        m,
        "face",
        domain=[t, p, q, r],
        records=data.faces,
        description="faces of tetrahedron t, counterclockwise from outside",
    )
    fixed = gp.Set(
        m, "fixed", domain=p, records=data.fixed, description="points that can't move"
    )

    # Variables
    position = gp.Variable(
        m,
        "position",
        domain=[p, a],
        records=data.position,
        description="coordinate a of point p",
    )
    position.fx[fixed[p], a] = position.l[p, a]
    volume = gp.Variable(m, "volume", domain=t, description="volume of tetrahedron t")
    volume.lo[t] = data.min_volume

    # Equations
    def total(place):
        """Six times the volume between the faces of a tetrahedron and the origin."""
        second, third = a.lead(1, "circular"), a.lead(2, "circular")
        cross = place[q, second] * place[r, third] - place[q, third] * place[r, second]
        return gp.Sum(face[t, p, q, r], gp.Sum(a, place[p, a] * cross))

    measure = gp.Equation(
        m, "measure", domain=t, description="volume of each tetrahedron"
    )
    measure[t] = 6 * volume[t] == total(position)
    volume.l[t] = total(position.l) / 6

    # Objective: 1 for a tetrahedron with equal edges, and more for all others
    squared_edges = gp.Sum(
        [edge[t, p, q], a], gp.math.sqr(position[p, a] - position[q, a])
    )
    badness = squared_edges / (12 * (3 * volume[t]) ** (2 / 3))

    return gp.Model(
        m,
        "tetrahedral_mesh_smoothing",
        equations=[measure],
        problem="NLP",
        sense="min",
        objective=gp.Sum(t, badness),
    )


def main(name: str = "gear") -> None:
    data = load(name)
    model = build_model(data)
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found for {name}: {model.status.name}")

    average = model.objective_value / len(data.corners)
    print(f"{name}: objective {model.objective_value:.6g}")
    print(f"{average:.4f} for each tetrahedron on average (1 is the best value)")


if __name__ == "__main__":
    main(*sys.argv[1:])
