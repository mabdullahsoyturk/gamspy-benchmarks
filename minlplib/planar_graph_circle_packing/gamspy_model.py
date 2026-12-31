"""Circle packing: circles that touch exactly when their nodes are neighbors."""

import sys

import gamspy as gp
import numpy as np

from minlplib.planar_graph_circle_packing.data_loader import Data, load

STARTS = 10


def build_model(data: Data, position: np.ndarray, radius: np.ndarray) -> gp.Model:
    """Build the model. The arrays are the start and have one row for each node."""
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.nodes, description="nodes")
    j = gp.Alias(m, "j", i)
    k = gp.Set(m, "k", records=["x", "y"], description="coordinates")
    edges = gp.Set(
        m, "edges", domain=[i, j], records=data.edges, description="neighbors"
    )
    corners = gp.Set(
        m, "corners", domain=i, records=list(data.corners), description="outer nodes"
    )

    # Parameters
    corner_position = gp.Parameter(
        m,
        "corner_position",
        domain=[i, k],
        records=np.array([data.corners.get(node, (0, 0)) for node in data.nodes]),
        description="position of the outer nodes",
    )

    # Variables
    x = gp.Variable(m, "x", domain=[i, k], description="centers of the circles")
    x.setRecords(position)
    x.fx[i, k].where[corners[i]] = corner_position[i, k]
    r = gp.Variable(m, "r", domain=i, description="radii of the circles")
    r.setRecords(radius)
    r.lo[i] = data.smallest_radius
    apart = gp.Variable(
        m,
        "apart",
        type="positive",
        domain=[i, j],
        description="how much two neighbors are too far apart",
    )
    overlap = gp.Variable(
        m,
        "overlap",
        type="positive",
        domain=[i, j],
        description="how much two neighbors overlap",
    )

    # Equations
    squared_distance = gp.Sum(k, gp.math.sqr(x[i, k] - x[j, k]))
    touch = gp.Equation(m, "touch", domain=[i, j], description="neighbors touch")
    touch[edges[i, j]] = (
        squared_distance == gp.math.sqr(r[i] + r[j]) + apart[i, j] - overlap[i, j]
    )
    separate = gp.Equation(
        m, "separate", domain=[i, j], description="other circles don't overlap"
    )
    separate[i, j].where[(gp.Ord(i) < gp.Ord(j)) & ~edges[i, j]] = (
        squared_distance >= gp.math.sqr(r[i] + r[j])
    )

    return gp.Model(
        m,
        "planar_graph_circle_packing",
        equations=m.getEquations(),
        problem=gp.Problem.NLP,
        sense=gp.Sense.MIN,
        objective=gp.Sum(edges[i, j], apart[i, j] + overlap[i, j]),
    )


def draw_graph(data: Data) -> np.ndarray:
    """Draw the graph without crossing edges, and return the positions.

    Each inner node lies in the middle of its neighbors. This is Tutte's method.
    """
    count = len(data.nodes)
    neighbors = np.zeros((count, count))
    for i, j in data.edges:
        neighbors[i, j] = neighbors[j, i] = 1
    degree = neighbors.sum(axis=1)
    system, right = np.diag(degree) - neighbors, np.zeros((count, 2))
    for node, position in data.corners.items():
        system[node] = np.eye(count)[node]
        right[node] = position
    return np.linalg.solve(system, right)


def choose_starts(data: Data, count: int) -> list[tuple[np.ndarray, np.ndarray]]:
    """Choose positions and radii: first the drawing, then slightly shifted ones.

    The first guess for a radius is half of the distance to the nearest neighbor.
    """
    random = np.random.default_rng(0)
    drawing = draw_graph(data)
    neighbors = np.zeros((len(data.nodes), len(data.nodes)), dtype=bool)
    for i, j in data.edges:
        neighbors[i, j] = neighbors[j, i] = True
    starts = []
    for number in range(count):
        position = drawing + (random.normal(0, 0.05, drawing.shape) if number else 0)
        distance = np.linalg.norm(position[:, None] - position[None], axis=2)
        nearest = np.where(neighbors, distance, np.inf).min(axis=1)
        starts.append((position, nearest / 2))
    return starts


def solve(data: Data, starts: list[tuple[np.ndarray, np.ndarray]]) -> gp.Model:
    """Solve the model from one start after the other until the circles fit."""
    for position, radius in starts:
        model = build_model(data, position, radius)
        model.solve()
        solved = model.status in (
            gp.ModelStatus.OptimalLocal,
            gp.ModelStatus.OptimalGlobal,
        )
        if solved and model.objective_value < 1e-6:
            return model
    sys.exit("No circle packing found")


def main() -> None:
    data = load()
    model = solve(data, choose_starts(data, STARTS))

    print(f"Total error: {model.objective_value:.6f}")
    radius = model.container["r"].toDict()
    for node, (x, y) in enumerate(model.container["x"].toDense()):
        print(f"Node {node}: center {x:.4f}, {y:.4f}, radius {radius[str(node)]:.4f}")


if __name__ == "__main__":
    main()
