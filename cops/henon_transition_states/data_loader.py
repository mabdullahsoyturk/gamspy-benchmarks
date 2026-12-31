"""Data of the Henon transition state problem.

COPS has no instance files. The area and its mesh are always the same, and an instance
is the number of points of the path between its two ends.
"""

import numpy as np

from common.transition_states import find_end, load_mesh, make_energy
from cops.lane_emden_transition_states.data_loader import Data, prepare


def load(points: str | int) -> Data:
    """Load the problem for a path with this many points, such as 20."""
    mesh = load_mesh("circle_rec")
    distance = np.linalg.norm(mesh.points, axis=1)  # from the center of the circle
    energy = make_energy(mesh, a=1, b=0, c=distance)
    # From a straight path, the solver gets worse results.
    return prepare(energy, find_end(mesh, energy), int(points), across=True)
