"""Choose sailing times for ships in a tidal port, so that they carry the most cargo."""

import sys

import gamspy as gp
import pandas as pd

from miplib.ship_scheduling.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    slots, _ = data.draft.shape
    tug_sets = [
        (ship, f"set-{number}", *tug_set)
        for ship, sets in zip(data.ships.index, data.tugs, strict=True)
        for number, tug_set in enumerate(sets, start=1)
    ]
    incoming = data.ships.index[data.ships["incoming"]]

    # Sets
    t = gp.Set(m, "t", records=range(1, slots + 1), description="time slots")
    u = gp.Alias(m, "u", t)
    s = gp.Set(
        m,
        "s",
        records=[f"ship-{ship}" for ship in data.ships.index],
        description="ships",
    )
    r = gp.Alias(m, "r", s)
    k = gp.Set(
        m,
        "k",
        records=sorted({tug_set for _, tug_set, _, _ in tug_sets}),
        description="sets of tugs",
    )
    comes = gp.Set(
        m,
        "comes",
        domain=s,
        records=[f"ship-{ship}" for ship in incoming],
        description="incoming ships",
    )
    leaves = gp.Set(m, "leaves", domain=s, description="outgoing ships")
    leaves[s] = ~comes[s]

    # Parameters
    draft = gp.Parameter(
        m, "draft", domain=[t, s], records=data.draft, description="largest draft in cm"
    )
    earliest = gp.Parameter(
        m, "earliest", domain=s, records=data.ships["earliest"].to_numpy()
    )
    tonnes = gp.Parameter(
        m,
        "tonnes",
        domain=s,
        records=data.ships["tonnes"].to_numpy(),
        description="cargo for each cm of the draft",
    )
    separation = gp.Parameter(
        m,
        "separation",
        domain=[s, r],
        records=data.separation,
        description="slots until the next ship can sail",
    )
    tugs = gp.Parameter(
        m,
        "tugs",
        domain=[s, k],
        records=[(f"ship-{ship}", k, tugs) for ship, k, tugs, _ in tug_sets],
        description="number of tugs in the set",
    )
    busy_time = gp.Parameter(
        m,
        "busy_time",
        domain=[s, k],
        records=[(f"ship-{ship}", k, time) for ship, k, _, time in tug_sets],
        description="slots for which the tugs are busy",
    )
    extra_time = gp.Parameter(
        m,
        "extra_time",
        domain=[s, r],
        records=data.extra_time,
        description="extra slots",
    )
    # An outgoing ship r is close to an incoming ship s if it sails less than this
    # number of slots after it.
    close = gp.Parameter(m, "close", domain=[s, r], description="slots")
    close[comes[s], leaves[r]] = gp.Smax(k, busy_time[s, k]) + extra_time[s, r]

    can = gp.Set(m, "can", domain=[s, t], description="the ship can sail in this slot")
    can[s, t] = (t.val >= earliest[s]) & (draft[t, s] > 0)

    # Variables
    sail = gp.Variable(
        m,
        "sail",
        type="binary",
        domain=[s, t],
        description="1 if the ship sails in this slot",
    )
    busy = gp.Variable(
        m, "busy", domain=[s, t], description="tugs that are busy with the ship"
    )
    extra = gp.Variable(
        m,
        "extra",
        type="positive",
        domain=s,
        description="tugs of incoming ships that are not ready for this ship",
    )
    # The largest number of tugs of an incoming ship
    most = max(
        (sum(tugs for tugs, _ in data.tugs[ship - 1]) for ship in incoming), default=0
    )
    extra.up[leaves] = most

    # Equations
    once = gp.Equation(m, "once", domain=s, description="a ship sails at most once")
    once[s] = gp.Sum(can[s, t], sail[s, t]) <= 1
    apart = gp.Equation(
        m, "apart", domain=[s, r, t], description="slots between two ships"
    )
    apart[s, r, t].where[gp.Ord(s) < gp.Ord(r)] = (
        sail[s, t].where[can[s, t]]
        + gp.Sum(
            can[r, u].where[
                (u.val > t.val - separation[r, s]) & (u.val < t.val + separation[s, r])
            ],
            sail[r, u],
        )
        <= 1
    )
    busy_tugs = gp.Equation(m, "busy_tugs", domain=[s, t], description="busy tugs")
    busy_tugs[s, t] = busy[s, t] == gp.Sum(
        gp.Domain(k, can[s, u]).where[
            (u.val <= t.val) & (u.val > t.val - busy_time[s, k])
        ],
        tugs[s, k] * sail[s, u],
    )
    enough_in = gp.Equation(
        m, "enough_in", domain=t, description="tugs for the incoming ships"
    )
    enough_in[t] = gp.Sum(comes[s], busy[s, t]) <= data.max_tugs
    enough_out = gp.Equation(
        m, "enough_out", domain=t, description="tugs for the outgoing ships"
    )
    enough_out[t] = gp.Sum(leaves[s], busy[s, t]) <= data.max_tugs
    # The number of all tugs is large enough to switch the next constraint off.
    all_tugs = sum(tugs for _, _, tugs, _ in tug_sets)
    enough_ready = gp.Equation(
        m, "enough_ready", domain=[s, t], description="tugs that are ready for a ship"
    )
    enough_ready[r, t].where[leaves[r] & can[r, t]] = gp.Sum(
        s.where[leaves[s]], busy[s, t]
    ) + extra[r] <= data.max_tugs + all_tugs * (1 - sail[r, t])
    # These are the tugs of ship s if it sails shortly before slot t, and 0 otherwise.
    not_ready = gp.Sum(
        gp.Domain(u, k).where[
            can[s, u] & (u.val < t.val) & (u.val > t.val - close[s, r])
        ],
        tugs[s, k] * sail[s, u],
    )
    extra_min = gp.Equation(
        m, "extra_min", domain=[s, r, t], description="tugs that are not ready"
    )
    extra_min[s, r, t].where[comes[s] & leaves[r] & can[r, t]] = extra[
        r
    ] >= not_ready - gp.Sum(k, tugs[s, k]) * (1 - sail[r, t])
    extra_max = gp.Equation(
        m,
        "extra_max",
        domain=[s, r, t],
        description="the number is the same for all incoming ships that sail",
    )
    extra_max[s, r, t].where[comes[s] & leaves[r] & can[r, t]] = extra[
        r
    ] <= not_ready + most * (2 - sail[r, t] - gp.Sum(can[s, u], sail[s, u]))

    return gp.Model(
        m,
        "ship_scheduling",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MAX,
        objective=gp.Sum(can[s, t], tonnes[s] * draft[t, s] * sail[s, t]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def get_slots(model: gp.Model) -> pd.Series:
    """Return the time slot of each ship that sails."""
    records = model.container["sail"].records
    chosen = records[records["level"] > 0.5]
    ships = chosen["s"].str.removeprefix("ship-").astype(int)
    return pd.Series(chosen["t"].astype(int).tolist(), index=ships.tolist())


def main(name: str = "3Ships") -> None:
    data = load(name)
    model = build_model(data)
    solve(model)
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    print(f"Cargo: {model.objective_value:,.0f} tonnes")
    print(f"Upper bound: {model.objective_estimation:,.0f}")
    for ship, slot in get_slots(model).sort_values().items():
        draft = data.draft[slot - 1, ship - 1]
        direction = "incoming" if data.ships.loc[ship, "incoming"] else "outgoing"
        print(f"Slot {slot}: ship {ship} ({direction}) with a draft of {draft} cm")


if __name__ == "__main__":
    main(*sys.argv[1:])
