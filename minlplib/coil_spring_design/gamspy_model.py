"""Coil spring design: the spring that carries its load with the least wire."""

import math
import sys

import gamspy as gp

from minlplib.coil_spring_design.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    w = gp.Set(m, "w", records=range(1, len(data.wires) + 1), description="wires")

    # Parameters
    diameter = gp.Parameter(
        m,
        "diameter",
        domain=w,
        records=list(enumerate(data.wires, start=1)),
        description="diameter of wire w",
    )

    # Variables
    choose = gp.Variable(
        m, "choose", type="binary", domain=w, description="1 if wire w is used"
    )
    coils = gp.Variable(
        m, "coils", type="integer", description="number of active coils"
    )
    wire = gp.Variable(m, "wire", description="diameter of the wire")
    coil = gp.Variable(
        m, "coil", description="diameter of the spring, from wire center to center"
    )
    give = gp.Variable(m, "give", description="deflection for each pound of load")
    coils.lo[...] = 1
    coils.up[...] = data.max_coils
    wire.lo[...] = min(data.wires)
    wire.up[...] = max(data.wires)
    coil.lo[...] = 2 * min(data.wires)
    # The spring gives way enough between the two loads, but not too much under the
    # preload.
    give.lo[...] = data.stroke / (data.max_load - data.preload)
    give.up[...] = data.max_deflection / data.preload
    # The solver starts from the thickest wire and a wide spring.
    wire.l[...] = max(data.wires)
    coil.l[...] = data.max_diameter - max(data.wires)
    coils.l[...] = 10

    # Equations
    one_wire = gp.Equation(m, "one_wire", description="one wire is used")
    one_wire[...] = gp.Sum(w, choose[w]) == 1

    wire_diameter = gp.Equation(
        m, "wire_diameter", description="the diameter is that of the chosen wire"
    )
    wire_diameter[...] = wire == gp.Sum(w, diameter[w] * choose[w])

    deflection = gp.Equation(
        m, "deflection", description="more, wider and thinner coils give way more"
    )
    deflection[...] = give == 8 * coils * coil**3 / (data.shear_modulus * wire**4)

    # The bend of the wire adds stress on its inner side. Wahl's factor is the usual
    # estimate for it.
    index = coil / wire
    wahl = (4 * index - 1) / (4 * index - 4) + 0.615 / index
    stress = gp.Equation(m, "stress", description="the wire withstands the stress")
    stress[...] = (
        8 * data.max_load * coil * wahl / (math.pi * wire**3) <= data.max_stress
    )
    slender = gp.Equation(
        m, "slender", description="the spring is wider than its wire is thick"
    )
    slender[...] = coil >= 1.1 * wire

    # The two coils at the ends don't deflect, and there is a small gap between coils.
    free_length = gp.Equation(
        m, "free_length", description="the spring without a load fits its space"
    )
    free_length[...] = (
        data.max_load * give + 1.05 * (coils + 2) * wire <= data.max_length
    )

    outer_diameter = gp.Equation(
        m, "outer_diameter", description="the spring isn't too wide"
    )
    outer_diameter[...] = coil + wire <= data.max_diameter

    wire_length = math.pi * coil * (coils + 2)
    return gp.Model(
        m,
        "coil_spring_design",
        equations=m.getEquations(),
        problem="MINLP",
        sense="min",
        objective=wire_length * math.pi * gp.math.sqr(wire) / 4,
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (
        gp.ModelStatus.Integer,
        gp.ModelStatus.OptimalLocal,
        gp.ModelStatus.OptimalGlobal,
    ):
        sys.exit(f"No solution found: {model.status.name}")

    wire, coil, coils = (
        model.container[name].toValue() for name in ("wire", "coil", "coils")
    )
    print(f"Volume of the wire: {model.objective_value:.5g} cubic inches")
    print(f"{coils:.0f} coils of wire that is {wire:.4g} inches thick")
    print(f"Outer diameter: {coil + wire:.4g} inches")


if __name__ == "__main__":
    main()
