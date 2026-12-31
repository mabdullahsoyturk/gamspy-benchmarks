"""Find the shortest Golomb ruler: all distances between its marks are different."""

import sys

import gamspy as gp


def get_simple_ruler(marks: int) -> list[int]:
    """Always add the first position that gives only new distances."""
    ruler, distances, position = [0], set(), 0
    while len(ruler) < marks:
        position += 1
        new = {position - mark for mark in ruler}
        if not new & distances:
            ruler.append(position)
            distances |= new
    return ruler


def build_model(marks: int) -> gp.Model:
    if marks < 3:
        raise ValueError("The model needs at least 3 marks")
    m = gp.Container()
    longest = get_simple_ruler(marks)[-1]

    # Sets
    i = gp.Set(m, "i", records=range(1, marks + 1), description="marks")
    j = gp.Alias(m, "j", alias_with=i)
    v = gp.Set(m, "v", records=range(1, longest + 1), description="distances")
    can = gp.Set(m, "can", domain=[i, j, v], description="possible distances")
    # There are `gaps` gaps between the marks i and j, and `others` other ones. All gaps
    # are different, so n of them have at least the length 1 + 2 + ... + n.
    gaps = j.val - i.val
    others = marks - 1 - gaps
    can[i, j, v] = (
        (gaps > 0)
        & (v.val >= gaps * (gaps + 1) / 2)
        & (v.val <= longest - others * (others + 1) / 2)
    )

    # Variables
    position = gp.Variable(
        m, "position", type="positive", domain=i, description="position of the mark"
    )
    is_distance = gp.Variable(
        m,
        "is_distance",
        type="binary",
        domain=[i, j, v],
        description="1 if the marks have this distance",
    )
    position.fx["1"] = 0

    # Equations
    one = gp.Equation(m, "one", domain=[i, j], description="two marks, one distance")
    one[i, j].where[gaps > 0] = gp.Sum(can[i, j, v], is_distance[i, j, v]) == 1
    link = gp.Equation(m, "link", domain=[i, j], description="meaning of the distance")
    link[i, j].where[gaps > 0] = position[j] - position[i] == gp.Sum(
        can[i, j, v], v.val * is_distance[i, j, v]
    )
    different = gp.Equation(
        m, "different", domain=v, description="no distance appears twice"
    )
    different[v] = gp.Sum(can[i, j, v], is_distance[i, j, v]) <= 1
    turn = gp.Equation(
        m, "turn", description="turn the ruler so that its first gap is the shorter one"
    )
    last, before = str(marks), str(marks - 1)
    turn[...] = position["2"] - position["1"] + 1 <= position[last] - position[before]

    return gp.Model(
        m,
        "golomb_ruler",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=position[last] - position["1"],
    )


def solve(model: gp.Model) -> None:
    # The best length is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(absolute_optimality_gap=0.99, relative_optimality_gap=0)
    model.solve(solver="CPLEX", options=options)


def main(marks: int) -> None:
    model = build_model(marks)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")
    print(f"Length: {model.objective_value:.0f}")
    ruler = model.container["position"].toDense()
    print("Marks:", ", ".join(f"{mark:.0f}" for mark in ruler))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
