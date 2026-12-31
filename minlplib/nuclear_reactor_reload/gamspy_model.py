"""Reload pattern of a nuclear reactor core, written in GAMSPy.

Each fuel bundle stays in the core for several cycles, and moves to another node at
each reload. Decide where each bundle goes, so that the reactor is as reactive as
possible at the end of the cycle, with no node producing too much power.
"""

import itertools
import random
import sys
import time

import gamspy as gp

from minlplib.nuclear_reactor_reload.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    nodes = [str(node) for node in range(1, data.nodes + 1)]
    ages = [str(age) for age in range(1, data.ages + 1)]
    steps = [str(step) for step in range(1, data.steps + 1)]

    i = gp.Set(m, "i", records=nodes, description="nodes of the core")
    j = gp.Alias(m, "j", i)
    a = gp.Set(m, "a", records=ages, description="age of a bundle in cycles")
    a2 = gp.Alias(m, "a2", a)
    b = gp.Set(
        m,
        "b",
        records=[str(x) for x in range(1, data.trajectories + 1)],
        description="trajectory: a bundle and the ones before and after it",
    )
    t = gp.Set(m, "t", records=steps, description="points in time in the cycle")
    t2 = gp.Alias(m, "t2", t)

    older = gp.Set(
        m,
        "older",
        domain=[a, a2],
        records=[(ages[x], ages[x - 1]) for x in range(1, data.ages)],
    )
    fresh_age = gp.Set(m, "fresh_age", domain=a, records=ages[:1])
    next_step = gp.Set(
        m,
        "next_step",
        domain=[t, t2],
        records=[(steps[x], steps[x + 1]) for x in range(data.steps - 1)],
    )
    start = gp.Set(m, "start", domain=t, records=steps[:1])
    end = gp.Set(m, "end", domain=t, records=steps[-1:])
    pair = gp.Set(
        m,
        "pair",
        domain=[i, j],
        records=[(str(x), str(y)) for x, y in data.halves],
        description="half nodes on the diagonal that hold the same bundle",
    )

    share = gp.Parameter(
        m,
        "share",
        domain=[i, j],
        records=data.coupling.astype({"node": str, "from": str}),
        description="how much the neutrons made in node j add to the flux in node i",
    )
    size = gp.Parameter(
        m, "size", domain=i, records=[(str(x), v) for x, v in data.size.items()]
    )
    # Loss of the multiplication factor in a step, per unit of power
    loss = data.burnup * data.power * data.cycle / (data.steps - 1)
    most_power = data.peak / sum(data.size.values())

    place = gp.Variable(
        m,
        "place",
        type="binary",
        domain=[i, a, b],
        description="1 if node i holds the bundle of age a in trajectory b",
    )
    flux = gp.Variable(m, "flux", type="positive", domain=[i, t])
    factor = gp.Variable(
        m,
        "factor",
        type="positive",
        domain=[i, t],
        description="multiplication factor of the bundle in node i (k infinity)",
    )
    reactivity = gp.Variable(
        m, "reactivity", type="positive", domain=t, description="k effective"
    )
    discharged = gp.Variable(
        m,
        "discharged",
        type="positive",
        domain=[a, b],
        description="factor of the bundle at the end of the cycle",
    )

    # Each bundle is in one node, or in two half nodes, and each node holds one bundle
    one_place = gp.Equation(m, "one_place", domain=[a, b])
    one_place[a, b] = gp.Sum(i, size[i] * place[i, a, b]) == 1
    one_bundle = gp.Equation(m, "one_bundle", domain=i)
    one_bundle[i] = gp.Sum([a, b], place[i, a, b]) == 1
    same_bundle = gp.Equation(m, "same_bundle", domain=[i, j, a, b])
    same_bundle[pair[i, j], a, b] = place[i, a, b] == place[j, a, b]

    # A bundle starts the cycle with the factor that it had at the end of the cycle
    # before, one age younger. A fresh bundle starts with the factor of new fuel.
    at_end = gp.Equation(m, "at_end", domain=[a, b])
    at_end[a, b] = discharged[a, b] == gp.Sum(
        [i, end[t]], size[i] * place[i, a, b] * factor[i, t]
    )
    reload = gp.Equation(m, "reload", domain=[i, t])
    reload[i, start[t]] = factor[i, t] == gp.Sum(
        [older[a, a2], b], place[i, a, b] * discharged[a2, b]
    ) + data.fresh * gp.Sum([fresh_age[a], b], place[i, a, b])

    # The flux is an eigenvector of the coupling matrix, with eigenvalue k effective
    balance = gp.Equation(m, "balance", domain=[i, t])
    balance[i, t] = (
        gp.Sum(j, share[i, j] * factor[j, t] * flux[j, t]) == reactivity[t] * flux[i, t]
    )
    # The fuel burns in proportion to the power of the node
    burn = gp.Equation(m, "burn", domain=[i, t, t2])
    burn[i, next_step[t, t2]] = (
        factor[i, t2] == factor[i, t] - loss * factor[i, t] * flux[i, t]
    )
    # The total power is 1, and no node has more than its limit
    total_power = gp.Equation(m, "total_power", domain=t)
    total_power[t] = gp.Sum(i, size[i] * factor[i, t] * flux[i, t]) == 1
    peak = gp.Equation(m, "peak", domain=[i, t])
    peak[i, t] = factor[i, t] * flux[i, t] <= most_power

    # Starting point of c-reload.mod
    flux.l[i, t] = data.fresh / 14
    factor.l[i, t] = data.fresh
    place.l[i, a, b] = 0.5

    return gp.Model(
        m,
        "nuclear_reactor_reload",
        equations=m.getEquations(),
        problem=gp.Problem.MINLP,
        sense=gp.Sense.MAX,
        objective=gp.Sum(end[t], reactivity[t]),
    )


Pattern = dict[str, tuple[str, str]]  # node -> (age, trajectory) of its bundle
LEVELS = ["flux", "factor", "reactivity", "discharged"]
FOUND = (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal)


class PatternSearch:
    """Improve a reload pattern by swapping the bundles of two nodes.

    For a fixed pattern, the rest of the model only describes the cycle, which
    CONOPT solves in a fraction of a second. A swap is kept if it raises k effective.
    """

    def __init__(self, model: gp.Model, data: Data, pattern: Pattern | None = None):
        """Start from the given pattern, or else from the solution of the model."""
        self.m = model.container
        self.fixed = gp.Model(
            self.m,
            "fixed_pattern",
            equations=self.m.getEquations(),
            problem=gp.Problem.RMINLP,
            sense=gp.Sense.MAX,
            objective=gp.Sum(
                self.m["end"][self.m["t"]], self.m["reactivity"][self.m["t"]]
            ),
        )
        # The second node of a pair of half nodes moves with the first
        self.partner = {str(x): str(y) for x, y in data.halves}
        self.movable = [
            str(node)
            for node in range(1, data.nodes + 1)
            if str(node) not in self.partner.values()
        ]
        if pattern is None:
            records = self.m["place"].records
            pattern = {
                row.i: (row.a, row.b) for row in records.itertuples() if row.level > 0.5
            }
        self.pattern = pattern
        self.levels = self._levels()
        self.value = self.evaluate(self.pattern)

    def _levels(self) -> dict:
        """The levels of the continuous variables that have any (none before a solve)"""
        return {
            name: self.m[name].records.copy()
            for name in LEVELS
            if self.m[name].records is not None
        }

    def evaluate(self, pattern: Pattern) -> float:
        """Solve the cycle of a pattern from the best levels so far. -1 if none."""
        for name, records in self.levels.items():
            self.m[name].setRecords(records)
        place = self.m["place"]
        place.fx[...] = 0
        for node, (age, trajectory) in pattern.items():
            place.fx[node, age, trajectory] = 1
        self.fixed.solve(solver="CONOPT")
        return self.fixed.objective_value if self.fixed.status in FOUND else -1

    def swap(self, pattern: Pattern, first: str, second: str) -> Pattern:
        new = dict(pattern)
        new[first], new[second] = pattern[second], pattern[first]
        for node in (first, second):
            if node in self.partner:
                new[self.partner[node]] = new[node]
        return new

    def try_pattern(self, pattern: Pattern) -> bool:
        value = self.evaluate(pattern)
        if value > self.value + 1e-9:
            self.pattern, self.value, self.levels = pattern, value, self._levels()
            return True
        return False

    def local_search(self) -> None:
        """Try all swaps until none of them helps."""
        improved = True
        while improved:
            improved = False
            for first, second in itertools.combinations(self.movable, 2):
                improved |= self.try_pattern(self.swap(self.pattern, first, second))

    def run(self, rounds: int, seed: int = 1, seconds: float = float("inf")) -> None:
        """Local search, then rounds that start it again after two random swaps.

        No round starts later than the given number of seconds after the start
        of this method (`solve` calls it after SBB has ended).
        """
        rng = random.Random(seed)
        stop = time.monotonic() + seconds
        self.local_search()
        for _ in range(rounds):
            if time.monotonic() > stop:
                break
            best = (self.pattern, self.value, self.levels)
            start = self.pattern
            for _ in range(2):
                start = self.swap(start, *rng.sample(self.movable, 2))
            self.pattern, self.value = start, self.evaluate(start)
            if self.value > 0:  # else keep the levels of the best pattern
                self.levels = self._levels()
            self.local_search()
            if self.value < best[1]:
                self.pattern, self.value, self.levels = best


def solve(
    data: Data, rounds: int = 0, seed: int = 1, seconds: float = float("inf")
) -> PatternSearch:
    """SBB finds a first pattern, and the swap search improves it."""
    model = build_model(data)
    model.solve(solver="SBB", options=gp.Options(time_limit=60))
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.Integer):
        raise RuntimeError(f"SBB found no pattern: {model.status.name}")
    search = PatternSearch(model, data)
    search.run(rounds, seed, seconds)
    return search


def main() -> None:
    data = load(sys.argv[1] if len(sys.argv) > 1 else "c-reload-14a")
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    seconds = float(sys.argv[3]) if len(sys.argv) > 3 else float("inf")
    search = solve(data, rounds, seconds=seconds)
    print(f"k effective at the end of the cycle: {search.value:.6f}")
    for node, (age, trajectory) in search.pattern.items():
        print(f"node {node:>2}: bundle of age {age}, trajectory {trajectory}")


if __name__ == "__main__":
    main()
