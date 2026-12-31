"""Data of the Lane-Emden transition state problem.

COPS has no instance files. The area and its mesh are always the same, and an instance
is the number of points of the path between its two ends.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from common.transition_states import (
    Energy,
    find_end,
    find_mountain_pass,
    load_mesh,
    make_energy,
)


@dataclass(frozen=True)
class Data:
    points: int  # of the path, without its two ends
    energy: Energy
    stiffness: pd.DataFrame  # node, node, number: only the ones that are not 0
    start: np.ndarray  # a path for the solver to start from, with a row for each point
    max_step: float  # largest distance between two neighbors on the path


def load(points: str | int) -> Data:
    """Load the problem for a path with this many points, such as 20."""
    mesh = load_mesh("rectangle")
    energy = make_energy(mesh, a=1, b=0, c=1)
    return prepare(energy, find_end(mesh, energy), int(points))


def prepare(energy: Energy, end: np.ndarray, points: int, across: bool = False) -> Data:
    """Prepare the path problem, which is the same for all three energies.

    The solver starts from a straight path, or from one across the mountain pass.
    """
    entries = energy.stiffness.stack()
    stops = [0 * end, end]
    if across:
        _, top = find_mountain_pass(energy)
        # The energy has fallen to 0 again at this multiple of the mountain pass.
        stops = [0 * end, top, np.sqrt(2) * top, end]
    return Data(
        points=points,
        energy=energy,
        stiffness=entries[entries != 0].reset_index(),
        start=walk(np.array(stops), points + 2),
        # As in COPS, the path can be twice as long as the straight one.
        max_step=2 * np.linalg.norm(end) / (points + 1),
    )


def walk(stops: np.ndarray, count: int) -> np.ndarray:
    """Return points at equal distances on the way from one stop to the next."""
    lengths = np.linalg.norm(np.diff(stops, axis=0), axis=1)
    passed = np.concatenate([[0], np.cumsum(lengths)])
    places = np.linspace(0, passed[-1], count)
    return np.column_stack([np.interp(places, passed, column) for column in stops.T])
