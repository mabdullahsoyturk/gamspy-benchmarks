"""Read TSPLIB files, for all five problem types.

The format is described in http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp95.pdf
Nodes are numbered from 1, as in the files. TSPLIB distances are always integers,
and published tour lengths only match if they are rounded exactly as described there.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Instance:
    """The contents of a file. Parts that the file does not have are None."""

    name: str
    type: str  # TSP, ATSP, HCP, SOP or CVRP
    dimension: int
    weight_type: str | None  # EXPLICIT, or the function that gives the distances
    matrix: np.ndarray | None  # explicit distances
    coordinates: pd.DataFrame | None  # node, x, y
    edges: pd.DataFrame | None  # from, to: the edges of an incomplete graph
    fixed_edges: pd.DataFrame | None  # from, to: edges every solution must contain
    demands: pd.DataFrame | None  # node, demand
    depots: list[int] | None
    capacity: int | None

    @property
    def nodes(self) -> list[int]:
        return list(range(1, self.dimension + 1))

    def distance_matrix(self) -> np.ndarray:
        """Return the distances as a matrix. Node 1 is in row and column 0."""
        if self.matrix is not None:
            return self.matrix
        x, y = self.coordinates[["x", "y"]].to_numpy().T
        return DISTANCES[self.weight_type](x, y)

    def distances(self) -> pd.DataFrame:
        """Return the distance between every ordered pair of different nodes."""
        matrix = self.distance_matrix()
        start, end = np.nonzero(~np.eye(self.dimension, dtype=bool))
        return pd.DataFrame(
            {"from": start + 1, "to": end + 1, "distance": matrix[start, end]}
        )


def read(path: Path) -> Instance:
    """Read a .tsp, .atsp, .hcp, .sop or .vrp file."""
    header, sections = _split(path.read_text(encoding="latin-1"))
    dimension = int(header["DIMENSION"])
    weights = sections.get("EDGE_WEIGHT_SECTION")
    fixed = sections.get("FIXED_EDGES_SECTION", sections.get("FIXED_EDGES"))
    return Instance(
        name=header["NAME"],
        type=header["TYPE"].split()[0],
        dimension=dimension,
        weight_type=header.get("EDGE_WEIGHT_TYPE"),
        matrix=weights
        and _matrix(_integers(weights), header["EDGE_WEIGHT_FORMAT"], dimension),
        coordinates=_table(sections.get("NODE_COORD_SECTION"), ["node", "x", "y"]),
        edges=_edges(sections.get("EDGE_DATA_SECTION")),
        fixed_edges=_edges(fixed),
        demands=_table(sections.get("DEMAND_SECTION"), ["node", "demand"]),
        depots=_until_end(sections.get("DEPOT_SECTION")),
        capacity=int(header["CAPACITY"]) if "CAPACITY" in header else None,
    )


def _split(text: str) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Split a file into its header entries and the numbers in each section."""
    header, sections, section = {}, {}, []
    for line in text.splitlines():
        if not line.strip():
            continue
        if not line.strip()[0].isalpha():
            section.extend(line.split())
            continue
        keyword, _, value = (part.strip() for part in line.partition(":"))
        if keyword == "EOF":
            break
        if value:
            header[keyword] = value
        else:
            section = []
            sections[keyword] = section
    return header, sections


def _integers(numbers: list[str]) -> list[int]:
    return [int(number) for number in numbers]


def _until_end(numbers: list[str] | None) -> list[int] | None:
    """Read a list that is terminated by -1."""
    return numbers and _integers(numbers[: numbers.index("-1")])


def _edges(numbers: list[str] | None) -> pd.DataFrame | None:
    return numbers and _table(_until_end(numbers), ["from", "to"])


def _table(numbers: list | None, columns: list[str]) -> pd.DataFrame | None:
    """Read rows of numbers. Every column except coordinates holds integers."""
    if not numbers:
        return None
    rows = np.array(numbers, dtype=float).reshape(-1, len(columns))
    table = pd.DataFrame(rows, columns=columns)
    return table.astype({column: int for column in columns if column not in ("x", "y")})


def _matrix(weights: list[int], layout: str, n: int) -> np.ndarray:
    """Arrange explicit distances in a full matrix."""
    if layout == "FULL_MATRIX":
        # SOP files repeat the dimension before the matrix.
        return np.array(weights[1:] if len(weights) == n * n + 1 else weights).reshape(
            n, n
        )

    # Reading one triangle by column is the same as reading the other one by row.
    triangle = {
        "UPPER_ROW": np.triu_indices(n, 1),
        "LOWER_COL": np.triu_indices(n, 1),
        "UPPER_DIAG_ROW": np.triu_indices(n),
        "LOWER_DIAG_COL": np.triu_indices(n),
        "LOWER_ROW": np.tril_indices(n, -1),
        "UPPER_COL": np.tril_indices(n, -1),
        "LOWER_DIAG_ROW": np.tril_indices(n),
        "UPPER_DIAG_COL": np.tril_indices(n),
    }[layout]
    matrix = np.zeros((n, n), dtype=int)
    matrix[triangle] = weights
    matrix.T[triangle] = weights
    return matrix


def _nint(x: np.ndarray) -> np.ndarray:
    """Round to the nearest integer, with halves rounded up."""
    return np.floor(x + 0.5).astype(int)


def _differences(values: np.ndarray) -> np.ndarray:
    return values[:, None] - values[None, :]


def _euclidean(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.sqrt(_differences(x) ** 2 + _differences(y) ** 2)


def _pseudo_euclidean(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    squares = _differences(x) ** 2 + _differences(y) ** 2
    return np.ceil(np.sqrt(squares / 10)).astype(int)


def _geographical(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Distances on the earth in kilometers. Coordinates are DDD.MM, not decimal.

    The documentation rounds the degrees, but that is a mistake: the TSPLIB FAQ and
    the published tour lengths truncate them.
    """
    latitude, longitude = (
        3.141592 * (np.trunc(c) + 5 * (c - np.trunc(c)) / 3) / 180 for c in (x, y)
    )
    q1 = np.cos(_differences(longitude))
    q2 = np.cos(_differences(latitude))
    q3 = np.cos(latitude[:, None] + latitude[None, :])
    angle = np.arccos(np.clip(0.5 * ((1 + q1) * q2 - (1 - q1) * q3), -1, 1))
    matrix = (6378.388 * angle + 1).astype(int)
    np.fill_diagonal(matrix, 0)
    return matrix


DISTANCES = {
    "EUC_2D": lambda x, y: _nint(_euclidean(x, y)),
    "CEIL_2D": lambda x, y: np.ceil(_euclidean(x, y)).astype(int),
    "ATT": _pseudo_euclidean,
    "GEO": _geographical,
}
