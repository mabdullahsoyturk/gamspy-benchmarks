"""Put electronic modules into frames and racks, with as few objects as possible."""

import sys

import gamspy as gp

from miplib.rack_configuration.data_loader import Data, load

# Modules that each type of element needs, all in one frame
NEEDS = [
    ("ElementA", "ModuleI", 1),
    ("ElementB", "ModuleII", 2),
    ("ElementC", "ModuleIII", 3),
    ("ElementD", "ModuleIV", 4),
]
FRAMES_IN_RACK = [("RackSingle", 4), ("RackDouble", 8)]
MODULES_IN_FRAME = 6


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    c = gp.Set(m, "c", records=list(data.limits), description="classes of objects")
    main = gp.Set(
        m,
        "main",
        domain=c,
        records=["Configuration", "Element", "Module", "Frame", "Rack"],
        description="classes that aren't a type of another class",
    )
    e = gp.Set(
        m,
        "e",
        domain=c,
        records=[element for element, _, _ in NEEDS],
        description="types of elements",
    )
    k = gp.Set(
        m,
        "k",
        domain=c,
        records=[*(module for _, module, _ in NEEDS), "ModuleV"],
        description="types of modules",
    )
    r = gp.Set(
        m,
        "r",
        domain=c,
        records=[rack for rack, _ in FRAMES_IN_RACK],
        description="types of racks",
    )
    f = gp.Set(
        m, "f", records=range(1, data.most_objects + 1), description="possible frames"
    )

    # Parameters
    needs = gp.Parameter(
        m, "needs", domain=[e, k], records=NEEDS, description="modules for an element"
    )
    frames = gp.Parameter(
        m, "frames", domain=r, records=FRAMES_IN_RACK, description="frames in a rack"
    )
    fewest = gp.Parameter(
        m,
        "fewest",
        domain=c,
        records=[(name, low) for name, (low, _) in data.limits.items()],
        description="smallest number of objects",
    )
    most = gp.Parameter(
        m,
        "most",
        domain=c,
        records=[(name, high) for name, (_, high) in data.limits.items()],
        description="largest number of objects",
    )

    # Variables
    number = gp.Variable(
        m, "number", type="integer", domain=c, description="objects of the class"
    )
    number.lo[c] = fewest[c]
    number.up[c] = most[c]
    number.fx["Configuration"] = 1
    use = gp.Variable(
        m, "use", type="binary", domain=f, description="1 if the frame exists"
    )
    place = gp.Variable(
        m,
        "place",
        type="integer",
        domain=[k, f],
        description="modules of the type in the frame",
    )
    place.up[k, f] = MODULES_IN_FRAME
    hold = gp.Variable(
        m,
        "hold",
        type="integer",
        domain=[e, f],
        description="elements with their modules in the frame",
    )
    hold.up[e, f] = MODULES_IN_FRAME

    # Equations
    space = gp.Equation(m, "space", domain=f, description="modules in the frame")
    space[f] = gp.Sum(k, place[k, f]) <= MODULES_IN_FRAME * use[f]
    complete = gp.Equation(
        m, "complete", domain=[k, f], description="modules are parts of an element"
    )
    complete[k, f].where[~k.sameAs("ModuleV")] = place[k, f] == gp.Sum(
        e, needs[e, k] * hold[e, f]
    )
    with_v = gp.Equation(
        m, "with_v", domain=f, description="modules of type II need one of type V"
    )
    with_v[f] = place["ModuleII", f] <= MODULES_IN_FRAME * place["ModuleV", f]
    order = gp.Equation(m, "order", domain=f, description="use the first frames")
    order[f].where[f.ord > 1] = use[f] <= use[f.lag(1)]
    full_racks = gp.Equation(m, "full_racks", description="racks have all their frames")
    full_racks[...] = number["Frame"] == gp.Sum(r, frames[r] * number[r])
    count_elements = gp.Equation(
        m, "count_elements", domain=e, description="elements of each type"
    )
    count_elements[e] = number[e] == gp.Sum(f, hold[e, f])
    count_modules = gp.Equation(
        m, "count_modules", domain=k, description="modules of each type"
    )
    count_modules[k] = number[k] == gp.Sum(f, place[k, f])
    count_frames = gp.Equation(m, "count_frames", description="frames")
    count_frames[...] = number["Frame"] == gp.Sum(f, use[f])
    all_elements = gp.Equation(m, "all_elements", description="all elements")
    all_elements[...] = number["Element"] == gp.Sum(e, number[e])
    all_modules = gp.Equation(m, "all_modules", description="all modules")
    all_modules[...] = number["Module"] == gp.Sum(k, number[k])
    all_racks = gp.Equation(m, "all_racks", description="all racks")
    all_racks[...] = number["Rack"] == gp.Sum(r, number[r])
    total = gp.Equation(m, "total", description="limit for all objects together")
    total[...] = gp.Sum(main, number[main]) <= data.most_objects

    return gp.Model(
        m,
        "rack_configuration",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(main, number[main]),
    )


def solve(model: gp.Model, time_limit: float = 3600) -> None:
    # The best value is an integer, so a gap below 1 proves the optimum.
    options = gp.Options(
        absolute_optimality_gap=0.99, relative_optimality_gap=0, time_limit=time_limit
    )
    model.solve(solver="CPLEX", options=options)


def main(name: str = "030_e6_cc") -> None:
    model = build_model(load(name))
    solve(model)
    if model.status in (
        gp.ModelStatus.InfeasibleGlobal,
        gp.ModelStatus.IntegerInfeasible,
        gp.ModelStatus.InfeasibleNoSolution,
    ):
        print("There is no such configuration")
        return
    if model.status not in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer):
        sys.exit(f"No solution found: {model.status.name}")

    m = model.container
    print(f"Objects: {model.objective_value:.0f}")
    print(f"Lower bound: {model.objective_estimation:.1f}")
    number = m["number"].records
    for kind, count in number[number["level"] > 0.5][["c", "level"]].to_numpy():
        print(f"  {kind}: {count:.0f}")
    place = m["place"].records
    print("Modules in the frames:")
    for frame, modules in place[place["level"] > 0.5].groupby("f", observed=True):
        parts = [f"{x:.0f} {kind}" for kind, x in modules[["k", "level"]].to_numpy()]
        print(f"  frame {frame}: {', '.join(parts)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
