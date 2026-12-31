import numpy as np
import pytest

from common import instances, tsplib

MIRROR = (
    "https://raw.githubusercontent.com/pdrozdowski/TSPLib.Net/"
    "5cb1449963fa56176c062ff806eb831dcbc07c54/TSPLIB95/tsp"
)


def read(tmp_path, text: str) -> tsplib.Instance:
    path = tmp_path / "instance.txt"
    path.write_text(text)
    return tsplib.read(path)


# The documentation gives the length of the tour 1, 2, ..., n for these instances, to
# check the distance functions.
@pytest.mark.download
@pytest.mark.parametrize(
    ("name", "sha256", "length"),
    [
        (
            "pcb442",
            "0f58bc2f1aa0023764ebc14b3b0dcb6e765ffe173963fdc1cb8443d969842b51",
            221440,
        ),
        (
            "att532",
            "ac1707613da7f07e65604dbfb52bdbcfe572747f01e776cc82d39659b52b18fc",
            309636,
        ),
        (
            "gr666",
            "9d34da64cbbf6de6e3488b8cd9aa8cc05672fcf78d97a23ac31ee2cec531e6cb",
            423710,
        ),
    ],
)
def test_distances_match_the_documentation(name, sha256, length):
    path = instances.fetch(f"{MIRROR}/{name}.tsp", sha256, "tsplib")
    matrix = tsplib.read(path).distance_matrix()
    assert matrix.diagonal(1).sum() + matrix[-1, 0] == length


@pytest.mark.parametrize(
    ("weight_type", "distance"),
    [("EUC_2D", 2), ("CEIL_2D", 3), ("ATT", 1)],
)
def test_distance_rounding(tmp_path, weight_type, distance):
    # The exact distance is sqrt(5) = 2.236, or sqrt(5 / 10) = 0.707 for ATT.
    instance = read(
        tmp_path,
        f"""NAME : tiny
TYPE : TSP
DIMENSION : 2
EDGE_WEIGHT_TYPE : {weight_type}
NODE_COORD_SECTION
1 0 0
2 1.0e+00 2.0
EOF
""",
    )
    assert instance.distance_matrix().tolist() == [[0, distance], [distance, 0]]


def test_geographical_distances_truncate_the_degrees(tmp_path):
    # 0.45 means 45 minutes, which is 0.75 degrees: 6378.388 * 0.75 * pi / 180 = 83.49.
    instance = read(
        tmp_path,
        """NAME: tiny
TYPE: TSP
DIMENSION: 2
EDGE_WEIGHT_TYPE: GEO
NODE_COORD_SECTION
1 0.00 0.00
2 0.45 0.00
""",
    )
    assert instance.distance_matrix().tolist() == [[0, 84], [84, 0]]


@pytest.mark.parametrize(
    ("layout", "weights"),
    [
        ("FULL_MATRIX", "0 1 2 1 0 3 2 3 0"),
        ("UPPER_ROW", "1 2 3"),
        ("LOWER_ROW", "1 2 3"),
        ("UPPER_COL", "1 2 3"),
        ("LOWER_COL", "1 2 3"),
        ("UPPER_DIAG_ROW", "0 1 2 0 3 0"),
        ("LOWER_DIAG_ROW", "0 1 0 2 3 0"),
        ("UPPER_DIAG_COL", "0 1 0 2 3 0"),
        ("LOWER_DIAG_COL", "0 1 2 0 3 0"),
    ],
)
def test_matrix_layouts(tmp_path, layout, weights):
    instance = read(
        tmp_path,
        f"""NAME: tiny
TYPE: TSP
DIMENSION: 3
EDGE_WEIGHT_TYPE: EXPLICIT
EDGE_WEIGHT_FORMAT: {layout}
EDGE_WEIGHT_SECTION
{weights}
EOF
""",
    )
    assert instance.distance_matrix().tolist() == [[0, 1, 2], [1, 0, 3], [2, 3, 0]]


def test_triangles_are_read_in_the_right_order(tmp_path):
    # With four nodes, reading by row and by column give different matrices.
    text = """NAME: tiny
TYPE: TSP
DIMENSION: 4
EDGE_WEIGHT_TYPE: EXPLICIT
EDGE_WEIGHT_FORMAT: {}
EDGE_WEIGHT_SECTION
12 13 14 23 24 34
"""
    by_row = [[0, 12, 13, 14], [12, 0, 23, 24], [13, 23, 0, 34], [14, 24, 34, 0]]
    by_column = [[0, 12, 13, 23], [12, 0, 14, 24], [13, 14, 0, 34], [23, 24, 34, 0]]
    for layout, expected in {
        "UPPER_ROW": by_row,
        "LOWER_COL": by_row,
        "UPPER_COL": by_column,
        "LOWER_ROW": by_column,
    }.items():
        instance = read(tmp_path, text.format(layout))
        assert instance.distance_matrix().tolist() == expected, layout


def test_a_matrix_with_missing_values_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        read(
            tmp_path,
            """NAME: tiny
TYPE: CVRP
DIMENSION: 3
EDGE_WEIGHT_TYPE: EXPLICIT
EDGE_WEIGHT_FORMAT: LOWER_DIAG_ROW
EDGE_WEIGHT_SECTION
1 2 3
""",
        )


def test_asymmetric_distances(tmp_path):
    # SOP files repeat the dimension before the matrix.
    instance = read(
        tmp_path,
        """NAME: tiny.sop
TYPE: SOP
DIMENSION: 2
EDGE_WEIGHT_TYPE: EXPLICIT
EDGE_WEIGHT_FORMAT: FULL_MATRIX
EDGE_WEIGHT_SECTION
2
0 5
-1 0
EOF
""",
    )
    assert np.array_equal(instance.matrix, [[0, 5], [-1, 0]])
    assert instance.distances().to_numpy().tolist() == [[1, 2, 5], [2, 1, -1]]


def test_vehicle_routing_data(tmp_path):
    instance = read(
        tmp_path,
        """NAME : tiny
COMMENT : (a comment: with a colon)
TYPE : CVRP
DIMENSION : 2
EDGE_WEIGHT_TYPE : EUC_2D
CAPACITY : 30
NODE_COORD_SECTION
1 0 0
2 3 4
DEMAND_SECTION
1 0
2 7
DEPOT_SECTION
 1
 -1
EOF
""",
    )
    assert (instance.type, instance.capacity, instance.depots) == ("CVRP", 30, [1])
    assert instance.demands.to_numpy().tolist() == [[1, 0], [2, 7]]
    assert instance.distances()["distance"].tolist() == [5, 5]


def test_hamiltonian_cycle_edges(tmp_path):
    instance = read(
        tmp_path,
        """NAME : tiny
TYPE : HCP
DIMENSION : 3
EDGE_DATA_FORMAT : EDGE_LIST
EDGE_DATA_SECTION
 1 2
 2 3
 3 1
-1
FIXED_EDGES :
 1 2
-1
EOF
""",
    )
    assert instance.nodes == [1, 2, 3]
    assert instance.edges.to_numpy().tolist() == [[1, 2], [2, 3], [3, 1]]
    assert instance.fixed_edges.to_numpy().tolist() == [[1, 2]]
