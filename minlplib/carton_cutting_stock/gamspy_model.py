"""Carton cutting stock: cut the board for boxes from long rolls with little waste."""

import sys

import gamspy as gp

from minlplib.carton_cutting_stock.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.orders.index, description="orders")
    j = gp.Alias(m, "j", i)
    p = gp.Set(m, "p", records=data.waste_cost.index, description="patterns")
    n = gp.Set(
        m,
        "n",
        records=range(1, data.most_pieces + 1),
        description="pieces of an order next to each other",
    )
    w = gp.Set(m, "w", records=data.paper_widths, description="widths of the paper")
    fits = gp.Set(
        m,
        "fits",
        domain=[i, p],
        records=data.allowed,
        description="the pattern can have this order",
    )
    apart = gp.Set(
        m,
        "apart",
        domain=[i, j],
        records=data.apart,
        description="orders that can't be in the same pattern",
    )

    # Parameters
    boxes = gp.Parameter(
        m, "boxes", domain=i, records=data.orders["boxes"], description="ordered"
    )
    length = gp.Parameter(
        m, "length", domain=i, records=data.orders["length"], description="mm"
    )
    width = gp.Parameter(
        m, "width", domain=i, records=data.orders["width"], description="mm"
    )
    waste_cost = gp.Parameter(
        m, "waste_cost", domain=p, records=data.waste_cost, description="of one m2"
    )

    # Variables
    use = gp.Variable(
        m, "use", type="binary", domain=p, description="1 if the pattern is used"
    )
    cut = gp.Variable(
        m,
        "cut",
        type="binary",
        domain=[i, p, n],
        description="1 if the pattern has n pieces of the order",
    )
    cut.up[i, p, n].where[~fits[i, p]] = 0
    paper = gp.Variable(
        m,
        "paper",
        type="binary",
        domain=[w, p],
        description="1 if the pattern is cut from paper of this width",
    )
    run = gp.Variable(
        m, "run", type="positive", domain=p, description="length of the pattern in m"
    )
    run_cut = gp.Variable(
        m,
        "run_cut",
        type="positive",
        domain=[i, p, n],
        description="run if the pattern has n pieces of the order, or 0",
    )
    run_paper = gp.Variable(
        m,
        "run_paper",
        type="positive",
        domain=[w, p],
        description="run if the paper has this width, or 0",
    )

    # Equations: patterns
    pieces = gp.Sum(gp.Domain(i, n).where[fits[i, p]], n.val * cut[i, p, n])
    count_pieces = gp.Equation(m, "count_pieces", domain=p)
    count_pieces[p] = pieces <= data.most_pieces * use[p]
    count_orders = gp.Equation(m, "count_orders", domain=p)
    count_orders[p] = (
        gp.Sum(gp.Domain(i, n).where[fits[i, p]], cut[i, p, n])
        <= data.most_orders * use[p]
    )
    one_count = gp.Equation(m, "one_count", domain=[i, p])
    one_count[fits[i, p]] = gp.Sum(n, cut[i, p, n]) <= 1
    keep_apart = gp.Equation(m, "keep_apart", domain=[i, j, p])
    keep_apart[apart[i, j], p] = (
        gp.Sum(n.where[fits[i, p]], cut[i, p, n])
        + gp.Sum(n.where[fits[j, p]], cut[j, p, n])
        <= 1
    )
    one_width = gp.Equation(m, "one_width", domain=p)
    one_width[p] = gp.Sum(w, paper[w, p]) == use[p]
    waste = gp.Sum(w, w.val * paper[w, p]) - gp.Sum(
        gp.Domain(i, n).where[fits[i, p]], n.val * width[i] * cut[i, p, n]
    )
    waste_low = gp.Equation(m, "waste_low", domain=p)
    waste_low[p] = waste >= data.min_waste * use[p]
    waste_high = gp.Equation(m, "waste_high", domain=p)
    waste_high[p] = waste <= data.max_waste * use[p]

    # Equations: length of the patterns
    run_low = gp.Equation(m, "run_low", domain=p)
    run_low[p] = run[p] >= data.min_run * use[p]
    run_high = gp.Equation(m, "run_high", domain=p)
    run_high[p] = run[p] <= data.max_run * use[p]
    cut_zero = gp.Equation(m, "cut_zero", domain=[i, p, n])
    cut_zero[fits[i, p], n] = run_cut[i, p, n] <= data.max_run * cut[i, p, n]
    cut_low = gp.Equation(m, "cut_low", domain=[i, p, n])
    cut_low[fits[i, p], n] = run_cut[i, p, n] >= run[p] - data.max_run * (
        1 - cut[i, p, n]
    )
    cut_high = gp.Equation(m, "cut_high", domain=[i, p, n])
    cut_high[fits[i, p], n] = run_cut[i, p, n] <= run[p]
    paper_zero = gp.Equation(m, "paper_zero", domain=[w, p])
    paper_zero[w, p] = run_paper[w, p] <= data.max_run * paper[w, p]
    paper_sum = gp.Equation(m, "paper_sum", domain=p)
    paper_sum[p] = gp.Sum(w, run_paper[w, p]) == run[p]

    # Equations: boxes
    made = (
        1000
        / length[i]
        * gp.Sum(gp.Domain(p, n).where[fits[i, p]], n.val * run_cut[i, p, n])
    )
    make_enough = gp.Equation(m, "make_enough", domain=i)
    make_enough[i] = made >= boxes[i]
    not_too_many = gp.Equation(m, "not_too_many", domain=i)
    not_too_many[i] = made <= (1 + data.extra) * boxes[i]

    # Objective. The widths are in mm and the lengths in m.
    all_paper = gp.Sum([w, p], waste_cost[p] * w.val / 1000 * run_paper[w, p])
    all_pieces = gp.Sum(
        gp.Domain(i, p, n).where[fits[i, p]],
        waste_cost[p] * n.val * width[i] / 1000 * run_cut[i, p, n],
    )
    return gp.Model(
        m,
        "carton_cutting_stock",
        equations=m.getEquations(),
        problem=gp.Problem.MIP,
        sense=gp.Sense.MIN,
        objective=all_paper - all_pieces + data.pattern_cost * gp.Sum(p, use[p]),
    )


def solve(model: gp.Model) -> None:
    model.solve(
        solver="CPLEX", options=gp.Options(relative_optimality_gap=0, threads=4)
    )


def main() -> None:
    model = build_model(load(*sys.argv[1:]))
    solve(model)

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"No optimal solution found: {model.status.name}")

    print(f"Cost: {model.objective_value:.3f}")
    m = model.container
    run = m["run"].toDict()
    widths = {p: w for (w, p), value in m["paper"].toDict().items() if value > 0.5}
    for pattern, width in sorted(widths.items()):
        cuts = [
            f"{n} x order {i}"
            for (i, p, n), value in m["cut"].toDict().items()
            if p == pattern and value > 0.5
        ]
        print(f"{run[pattern]:.1f} m, {width} mm wide: {', '.join(cuts)}")


if __name__ == "__main__":
    main()
