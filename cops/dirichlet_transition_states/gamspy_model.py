"""Dirichlet transition state: find the lowest path across a ridge of energy.

The model is the same as for the Lane-Emden problem. Only the energy is different.
"""

import sys

from cops.dirichlet_transition_states.data_loader import load
from cops.lane_emden_transition_states.gamspy_model import run


def main(points: str = "20") -> None:
    run(load(points))


if __name__ == "__main__":
    main(*sys.argv[1:])
