import cmath
from dataclasses import replace
from math import inf, radians

import gamspy as gp
import numpy as np
import pytest

from common.reference import Proven, Published
from minlplib.ac_optimal_power_flow.data_loader import (
    Data,
    compute_arcs,
    load,
    read_case,
    read_table,
)
from minlplib.ac_optimal_power_flow.gamspy_model import build_model


def check(model: gp.Model, name: str, simple: bool, lines_off: tuple = ()) -> None:
    """Compute the flows with complex numbers from the file, and check all limits."""
    small = 1e-5
    text = read_case(name)
    bus, gen, branch, cost = (
        read_table(text, table) for table in ("bus", "gen", "branch", "gencost")
    )
    base = 100
    m = model.container
    size, angle = m["voltage"].toDict(), m["angle"].toDict()
    voltage = {
        int(row[0]): cmath.rect(size[f"bus-{int(row[0])}"], angle[f"bus-{int(row[0])}"])
        for row in bus
    }
    left = {}
    for row in bus:
        number, _, demand_p, demand_q, shunt_g, shunt_b = row[:6]
        value = abs(voltage[number])
        assert row[12] - small <= value <= row[11] + small
        shunt = 0 if simple else complex(shunt_g, -shunt_b) * value**2
        left[number] = -complex(demand_p, demand_q) - shunt
    total = 0
    make_p, make_q = m["make_p"].toDict(), m["make_q"].toDict()
    for number, (row, price) in enumerate(zip(gen, cost, strict=True), start=1):
        p, q = (base * v[f"generator-{number}"] for v in (make_p, make_q))
        assert row[9] - small <= p <= row[8] + small
        assert row[4] - small <= q <= row[3] + small
        left[row[0]] += complex(p, q)
        total += price[4] * p**2 + price[5] * p + price[6]
    for number, row in enumerate(branch, start=1):
        if f"line-{number}" in lines_off:
            continue
        start, end, resistance, reactance, charging, limit = row[:6]
        ratio, shift = (1, 0) if simple else (row[8] or 1, row[9])
        # The transformer is at the start of the line.
        behind = voltage[start] / cmath.rect(ratio, radians(shift))
        series = (behind - voltage[end]) / complex(resistance, reactance)
        current = series + 0.5j * charging * behind
        back = -series + 0.5j * charging * voltage[end]
        for place, power in (
            (start, base * behind * current.conjugate()),
            (end, base * voltage[end] * back.conjugate()),
        ):
            assert abs(power) <= (limit or inf) + small
            left[place] -= power
    assert max(abs(rest) for rest in left.values()) < 1e-3
    assert total == pytest.approx(model.objective_value)


def find_lower_bound(data: Data, may_switch: bool = False) -> float:
    """Return a cost that no solution can beat, from a convex relaxation.

    The squares and products of the voltages become variables of their own. For the two
    ends of a line, the product has a part with the cosine of the angle between them and
    a part with the sine. The squares of these two parts add up to the product of the
    squared voltages, and the relaxation only asks that they don't add up to more. If
    `may_switch` is true, lines can be off, and then these variables are 0 for the line.
    """
    m = gp.Container()
    sqr = gp.math.sqr
    buses, generators = data.buses, data.generators
    # A line has two arcs, and the sine has the opposite sign for the second one.
    sign = np.where(data.arcs.duplicated("line"), -1, 1)
    arcs = data.arcs.assign(sign=sign)
    i = gp.Set(m, "i", records=buses.index)
    j = gp.Alias(m, "j", i)
    g = gp.Set(m, "g", records=generators.index)
    k = gp.Set(m, "k", records=arcs["line"].unique())
    at = gp.Set(m, "at", domain=[g, i], records=list(generators["bus"].items()))
    ends = arcs[["line", "start", "end"]]
    arc = gp.Set(m, "arc", domain=[k, i, j], records=ends)
    first = gp.Set(m, "first", domain=[k, i, j], records=ends[sign == 1])

    def by_bus(name: str, values) -> gp.Parameter:
        return gp.Parameter(m, name, domain=i, records=values.reset_index())

    def by_generator(name: str) -> gp.Parameter:
        return gp.Parameter(m, name, domain=g, records=generators[name].reset_index())

    own_g, own_b, other_g, other_b, direction = (
        gp.Parameter(
            m, name, domain=[k, i, j], records=arcs[["line", "start", "end", name]]
        )
        for name in ("own_g", "own_b", "other_g", "other_b", "sign")
    )
    demand_p, demand_q, shunt_g, shunt_b = (
        by_bus(name, buses[name])
        for name in ("demand_p", "demand_q", "shunt_g", "shunt_b")
    )
    least = by_bus("least", buses["least_voltage"] ** 2)
    most = by_bus("most", buses["most_voltage"] ** 2)
    limit = gp.Parameter(m, "limit", domain=k, records=data.limits.reset_index())

    on = gp.Variable(m, "on", type="binary", domain=k)
    if not may_switch:
        on.fx[k] = 1
    square = gp.Variable(m, "squared", type="positive", domain=i)
    # The square at the end of a line, or 0 if the line is off
    part = gp.Variable(m, "part", type="positive", domain=[k, i])
    cosine, sine = (gp.Variable(m, name, domain=k) for name in ("cosine", "sine"))
    make_p, make_q = (gp.Variable(m, name, domain=g) for name in ("make_p", "make_q"))
    make_p.lo[g], make_p.up[g] = by_generator("least_p")[g], by_generator("most_p")[g]
    make_q.lo[g], make_q.up[g] = by_generator("least_q")[g], by_generator("most_q")[g]
    square.lo[i], square.up[i] = least[i], most[i]
    flow_p, flow_q = (
        gp.Variable(m, name, domain=[k, i, j]) for name in ("flow_p", "flow_q")
    )

    def add(name: str, domain: list) -> gp.Equation:
        return gp.Equation(m, name, domain=domain)

    add("part_lo", [k, i, j])[arc[k, i, j]] = part[k, i] >= least[i] * on[k]
    add("part_up", [k, i, j])[arc[k, i, j]] = part[k, i] <= most[i] * on[k]
    rest = square[i] - part[k, i]
    add("rest_lo", [k, i, j])[arc[k, i, j]] = rest >= least[i] * (1 - on[k])
    add("rest_up", [k, i, j])[arc[k, i, j]] = rest <= most[i] * (1 - on[k])
    add("cone", [k, i, j])[first[k, i, j]] = (
        sqr(cosine[k]) + sqr(sine[k]) <= part[k, i] * part[k, j]
    )
    add("power_p", [k, i, j])[arc[k, i, j]] = flow_p[arc] == (
        own_g[arc] * part[k, i]
        + other_g[arc] * cosine[k]
        + other_b[arc] * direction[arc] * sine[k]
    )
    add("power_q", [k, i, j])[arc[k, i, j]] = flow_q[arc] == (
        -own_b[arc] * part[k, i]
        + other_g[arc] * direction[arc] * sine[k]
        - other_b[arc] * cosine[k]
    )
    add("line_limit", [k, i, j])[arc[k, i, j]].where[limit[k] > 0] = sqr(
        flow_p[arc]
    ) + sqr(flow_q[arc]) <= sqr(limit[k])
    add("balance_p", [i])[i] = gp.Sum(at[g, i], make_p[g]) - demand_p[i] == (
        shunt_g[i] * square[i] + gp.Sum(arc[k, i, j], flow_p[arc])
    )
    add("balance_q", [i])[i] = gp.Sum(at[g, i], make_q[g]) - demand_q[i] == (
        -shunt_b[i] * square[i] + gp.Sum(arc[k, i, j], flow_q[arc])
    )
    power = data.base * make_p[g]
    prices = [by_generator(name)[g] for name in ("square", "linear", "fixed")]
    cost = gp.Sum(g, prices[0] * sqr(power) + prices[1] * power + prices[2])
    # The solver is more accurate if the cost isn't a large number.
    scale = 1000
    model = gp.Model(
        m,
        "relaxation",
        equations=m.getEquations(),
        problem=gp.Problem.MIQCP,
        sense=gp.Sense.MIN,
        objective=cost / scale,
    )
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=1e-6))
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.Integer)
    return scale * model.objective_estimation


def solve(name: str, simple: bool) -> float:
    model = build_model(load(name, simple))
    model.solve(solver="CONOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    check(model, name, simple)
    return model.objective_value


@pytest.mark.parametrize(("simple", "cost"), [(False, 5878.8530), (True, 5882.1418)])
def test_example(simple: bool, cost: float):
    """CONOPT only finds local optima, but no solution can cost less than this bound."""
    reference = Proven(cost, "our own solve and a convex relaxation")
    assert reference.matches(solve("example", simple))
    assert reference.matches(find_lower_bound(load("example", simple)))


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "instance", "reference"),
    [
        ("case9", "powerflow0009r", 5296.686204),
        ("case14", "powerflow0014r", 8082.58169),
    ],
)
def test_published(name: str, instance: str, reference: float):
    """MINLPLib's instances have no transformers and no shunts."""
    cost = solve(name, simple=True)
    assert Published(reference, f"MINLPLib, {instance}").matches(cost)
    # The effect of the transformers and shunts is larger than this tolerance.
    assert cost == pytest.approx(reference, rel=1e-6)


@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "cost"), [("case9", 5296.6862), ("case14", 8081.5247)]
)
def test_full_case(name: str, cost: float):
    assert solve(name, simple=False) == pytest.approx(cost, rel=1e-6)


def test_line_limits():
    """The limits don't matter much in the example, so this test lowers them."""
    data = load("example")
    limits = 0.8 * data.limits
    model = build_model(replace(data, limits=limits))
    model.solve(solver="CONOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    check(model, "example", simple=False)
    m = model.container
    flow_p, flow_q = m["flow_p"].toDict(), m["flow_q"].toDict()
    share = max(
        abs(complex(p, flow_q[arc])) / limits[arc[0]] for arc, p in flow_p.items()
    )
    assert share == pytest.approx(1, abs=1e-6)
    assert model.objective_value > 5878.8530 + 1


def test_shunt_conductance():
    """No case here has a shunt that uses active power, so this test adds one."""
    data = load("example")
    shunt_g = data.buses["shunt_g"].copy()
    shunt_g["bus-1"] = 0.2
    data = replace(data, buses=data.buses.assign(shunt_g=shunt_g))
    model = build_model(data)
    model.solve(solver="CONOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    assert model.objective_value > 5878.8530 + 1
    assert model.objective_value == pytest.approx(find_lower_bound(data), rel=1e-4)


def test_phase_shift():
    """No case here has a transformer that shifts the angle, so this test has one."""
    impedance, charging = 0.02 + 0.3j, 0.4
    tap = cmath.rect(0.95, radians(10))
    row = [1, 2, impedance.real, impedance.imag, charging, 0, 0, 0, 0.95, 10]
    arcs = compute_arcs(np.array([row]), ["line-1"], {1: "bus-1", 2: "bus-2"}, False)
    first, second = cmath.rect(1.02, 0.1), cmath.rect(0.98, -0.2)
    # The transformer is at the start of the line and doesn't lose power.
    behind = first / tap
    through = (behind - second) / impedance
    current = (through + 0.5j * charging * behind) / tap.conjugate()
    back = -through + 0.5j * charging * second
    expected = [(first, second, current), (second, first, back)]
    for (own, other, result), arc in zip(expected, arcs.itertuples(), strict=True):
        own_part = complex(arc.own_g, arc.own_b) * own
        other_part = complex(arc.other_g, arc.other_b) * other
        assert own_part + other_part == pytest.approx(result)
