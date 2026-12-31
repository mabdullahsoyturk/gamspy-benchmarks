"""Data of the Dirichlet transition state problem.

COPS has no instance files. The area and its mesh are always the same, and an instance
is the number of points of the path between its two ends.
"""

from common.transition_states import find_end, load_mesh, make_energy
from cops.lane_emden_transition_states.data_loader import Data, prepare

EPSILON = 0.1  # as in the COPS report


def load(points: str | int) -> Data:
    """Load the problem for a path with this many points, such as 20."""
    mesh = load_mesh("circle")
    energy = make_energy(mesh, a=EPSILON**2, b=1, c=1)
    return prepare(energy, find_end(mesh, energy), int(points))
