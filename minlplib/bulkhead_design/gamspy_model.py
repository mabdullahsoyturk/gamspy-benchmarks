"""Bulkhead design: the lightest corrugated wall that holds the load of a tanker."""

import sys

import gamspy as gp

from minlplib.bulkhead_design.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Height of the water above the base and the middle of each panel
    base = data.water_above + data.length.cumsum()
    middle = base - data.length / 2

    # Sets
    p = gp.Set(m, "p", records=data.length.index, description="panels")

    # Parameters
    length = gp.Parameter(
        m, "length", domain=p, records=data.length, description="height of panel p"
    )
    # The bending moment of a panel that is held on both sides is its load times its
    # height, divided by 12.
    bending = gp.Parameter(
        m,
        "bending",
        domain=p,
        records=data.water_density * middle * data.length**2 / 12 / data.max_stress,
        description="section modulus that each centimeter of width needs",
    )
    plate = gp.Parameter(
        m,
        "plate",
        domain=p,
        records=data.plate_factor * base**0.5,
        description="thickness that each centimeter between two folds needs",
    )

    # Variables
    thickness = gp.Variable(
        m, "thickness", domain=p, description="thickness of the plate of panel p"
    )
    flange = gp.Variable(
        m, "flange", type="positive", description="width of the flat part of a fold"
    )
    web = gp.Variable(
        m, "web", type="positive", description="width of the slanted part of a fold"
    )
    depth = gp.Variable(m, "depth", type="positive", description="depth of a fold")
    thickness.lo[p] = data.min_thickness
    thickness.l[p] = 1.2
    web.lo[...] = 1
    flange.l[...] = 45
    web.l[...] = 45
    depth.l[...] = 30

    # Equations
    # Seen from above, a fold is a flange and a web, which leads back by its depth.
    pitch = flange + gp.math.sqrt(gp.math.sqr(web) - gp.math.sqr(depth))
    modulus = depth * thickness[p] * (data.flange_effectiveness * flange + web / 3) / 2

    slanted = gp.Equation(m, "slanted", description="the web is as wide as it is deep")
    slanted[...] = web >= depth

    strength = gp.Equation(
        m, "strength", domain=p, description="panel p withstands the bending"
    )
    strength[p] = modulus >= bending[p] * pitch

    stiffness = gp.Equation(
        m, "stiffness", domain=p, description="panel p is stiff enough"
    )
    stiffness[p] = modulus * depth / 2 >= 2.2 * (bending[p] * pitch) ** (4 / 3)

    flange_plate = gp.Equation(
        m, "flange_plate", domain=p, description="the flange holds the water"
    )
    flange_plate[p] = thickness[p] >= plate[p] * flange + data.corrosion

    web_plate = gp.Equation(
        m, "web_plate", domain=p, description="the web holds the water"
    )
    web_plate[p] = thickness[p] >= plate[p] * web + data.corrosion

    folds = data.width / pitch
    volume = folds * (flange + web) * gp.Sum(p, thickness[p] * length[p])
    return gp.Model(
        m,
        "bulkhead_design",
        equations=m.getEquations(),
        problem="NLP",
        sense="min",
        objective=data.steel_density * volume / 1000,
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    # The solver for this type of model finds local optima.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found: {model.status.name}")

    print(f"Weight of the bulkhead: {model.objective_value:.6g} tons")
    for name in ("flange", "web", "depth"):
        print(f"{name}: {model.container[name].toValue():.1f} cm")
    for panel, thickness in model.container["thickness"].toDict().items():
        print(f"{panel} panel: {thickness:.2f} cm thick")


if __name__ == "__main__":
    main()
