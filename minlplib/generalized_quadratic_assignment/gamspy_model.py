"""Generalized quadratic assignment: give departments a place with enough space."""

import sys

import gamspy as gp
import numpy as np

from minlplib.generalized_quadratic_assignment.data_loader import Data, load

# Each step lets a few departments move to any place, or more of them between a few
# places.
ANYWHERE = 4
MOVES = 9
PLACES = 6
# Steps without a better solution before some departments have to leave their place
PATIENCE = 12
LEAVE = 3
ROUNDS = 60
OPTIONS = gp.Options(relative_optimality_gap=1e-6, time_limit=5, threads=4)


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    departments, places = data.cost.shape

    # Sets
    i = gp.Set(
        m,
        "i",
        records=[f"department-{number}" for number in range(1, departments + 1)],
        description="departments",
    )
    j = gp.Alias(m, "j", i)
    p = gp.Set(
        m,
        "p",
        records=[f"place-{number}" for number in range(1, places + 1)],
        description="places",
    )
    q = gp.Alias(m, "q", p)

    # Parameters
    traffic = gp.Parameter(
        m,
        "traffic",
        domain=[i, j],
        records=data.traffic,
        description="cost for a distance of 1",
    )
    distance = gp.Parameter(
        m,
        "distance",
        domain=[p, q],
        records=data.distance,
        description="between two places",
    )
    cost = gp.Parameter(
        m,
        "cost",
        domain=[i, p],
        records=data.cost,
        description="of a department at a place",
    )
    size = gp.Parameter(
        m, "size", domain=i, records=data.size, description="of a department"
    )
    space = gp.Parameter(
        m, "space", domain=p, records=data.space, description="at a place"
    )

    # Variables
    choose = gp.Variable(
        m,
        "choose",
        type="binary",
        domain=[i, p],
        description="1 if the department gets this place",
    )

    # Equations
    one_place = gp.Equation(m, "one_place", domain=i, description="each has one place")
    one_place[i] = gp.Sum(p, choose[i, p]) == 1
    enough_space = gp.Equation(
        m, "enough_space", domain=p, description="departments fit at a place"
    )
    enough_space[p] = gp.Sum(i, size[i] * choose[i, p]) <= space[p]

    # Objective
    return gp.Model(
        m,
        "generalized_quadratic_assignment",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=gp.Sum([i, p], cost[i, p] * choose[i, p])
        + gp.Sum(
            [i, j, p, q],
            traffic[i, j] * distance[p, q] * choose[i, p] * choose[j, q],
        ),
    )


def find_start(data: Data, rng: np.random.Generator) -> np.ndarray:
    """Return a random place for each department, with enough space for all of them."""
    while True:
        left = data.space.copy()
        places = np.full(len(data.size), -1)
        for department in np.argsort(-data.size):
            fitting = np.flatnonzero(left >= data.size[department])
            if len(fitting) == 0:
                break
            places[department] = rng.choice(fitting)
            left[places[department]] -= data.size[department]
        else:
            return places


def solve(data: Data, target: float = 0) -> tuple[float, np.ndarray]:
    """Return the best cost and the place of each department.

    The full model is too hard, so each step lets only some departments move. If this
    doesn't help any more, a few departments have to leave their place, and the search
    goes on from there. It stops early at the target.
    """
    model = build_model(data)
    m = model.container
    i, p, choose = m["i"], m["p"], m["choose"]
    allowed = gp.Parameter(m, "allowed", domain=[i, p], description="1 if possible")
    departments, places = data.cost.shape
    everyone = np.arange(departments)
    rng = np.random.default_rng(2)

    def improve(current: np.ndarray, leave: int = 0) -> tuple[float, np.ndarray]:
        """Take one step from the current places."""
        mask = np.zeros((departments, places))
        mask[everyone, current] = 1
        if leave or rng.random() < 0.5:
            movers = rng.choice(departments, ANYWHERE + leave, replace=False)
            mask[movers] = 1
            mask[movers[:leave], current[movers[:leave]]] = 0
        else:
            some = rng.choice(places, min(PLACES, places), replace=False)
            there = rng.permutation(np.flatnonzero(np.isin(current, some)))
            mask[np.ix_(there[:MOVES], some)] = 1
        allowed.setRecords(mask)
        choose.up[i, p] = allowed[i, p]
        model.solve(solver="CPLEX", options=OPTIONS)
        if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
            return float("inf"), current
        return model.objective_value, choose.toDense().argmax(axis=1)

    best, best_places = float("inf"), find_start(data, rng)
    for number in range(ROUNDS):
        cost, current = improve(best_places, leave=LEAVE if number else 0)
        patience = PATIENCE
        while patience > 0 and cost > target:
            found, new = improve(current)
            patience = PATIENCE if found < cost - 0.5 else patience - 1
            if found < cost:
                cost, current = found, new
        if cost < best:
            best, best_places = cost, current
        if best <= target:
            break
    if best == float("inf"):
        sys.exit("No solution found")
    return best, best_places


def main() -> None:
    data = load(*sys.argv[1:2])
    cost, places = solve(data, data.best_known)

    print(f"Cost: {cost:,.0f}")
    for place in range(data.cost.shape[1]):
        there = np.flatnonzero(places == place)
        names = " ".join(str(number + 1) for number in there)
        used = data.size[there].sum()
        print(f"Place {place + 1}: {used:.0f} of {data.space[place]:.0f}, {names}")


if __name__ == "__main__":
    main()
