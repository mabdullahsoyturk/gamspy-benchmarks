"""Winding factor: how many slots make the magnetic field of a motor smooth."""

import math
import sys

import gamspy as gp

from minlplib.winding_factor.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    h = gp.Set(m, "h", records=[1, *data.harmonics], description="orders of the waves")
    unwanted = gp.Set(
        m, "unwanted", domain=h, records=data.harmonics, description="unwanted waves"
    )

    # Variables
    slots = gp.Variable(
        m, "slots", type="integer", description="slots for each phase and pole"
    )
    factor = gp.Variable(
        m, "factor", domain=h, description="winding factor of the wave of order h"
    )
    slots.lo[...] = 1
    slots.up[...] = data.max_slots
    slots.l[...] = 2
    factor.lo["1"] = data.min_factor

    # Equations
    # A pole covers half a wave, which is pi. Its slots are spread evenly.
    pole = data.phases * slots
    angle = math.pi / pole

    # The coils of a phase are in neighboring slots, so their waves add up only in part.
    spread = gp.math.sin(h.val * slots * angle / 2) / (
        slots * gp.math.sin(h.val * angle / 2)
    )
    # A coil that is shorter than a pole catches only a part of each wave.
    span = gp.math.sin(h.val * math.pi / 2 * (pole - data.shortening) / pole)

    combined = gp.Equation(
        m, "combined", domain=h, description="factor from spread and coil span"
    )
    combined[h] = factor[h] == spread * span

    return gp.Model(
        m,
        "winding_factor",
        equations=[combined],
        problem="MINLP",
        sense="min",
        objective=gp.Sum(unwanted[h], gp.math.sqr(factor[h])),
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

    print(f"Slots for each phase and pole: {model.container['slots'].toValue():.0f}")
    print(f"Sum of the squared unwanted factors: {model.objective_value:.6g}")
    for order, factor in model.container["factor"].toDict().items():
        print(f"Wave of order {order}: {factor:.4f}")


if __name__ == "__main__":
    main()
