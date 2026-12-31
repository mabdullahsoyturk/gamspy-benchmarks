# Uncapacitated p-median

Choose $`p`$ vertices of a network as medians, and assign every vertex to a median. Minimize the total distance between the vertices and their medians. For example, the medians can be schools and the vertices the villages that they serve.

## Formulation

**Sets**

- $`i, j \in V`$: vertices

**Parameters**

- $`d_{ij}`$: length of the shortest path between the vertices $`i`$ and $`j`$ (`distance` in the code)
- $`p`$: number of medians (`data.p` in the code)

**Variables**

- $`y_j \in \{0, 1\}`$: 1 if vertex $`j`$ is a median (`median` in the code)
- $`x_{ij} \ge 0`$: share of vertex $`i`$ that is assigned to median $`j`$ (`assign` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in V} \sum_{j \in V} d_{ij} x_{ij} \\
\text{s.t.} \quad & \sum_{j \in V} x_{ij} = 1 && \forall i \in V \\
& x_{ij} \le y_j && \forall i, j \in V \\
& \sum_{j \in V} y_j = p \\
& y_j \in \{0, 1\},\ x_{ij} \ge 0 && \forall i, j \in V
\end{aligned}
```

The shares $`x_{ij}`$ don't need to be binary. Once the medians are chosen, it is always optimal to assign each vertex to the closest one only.

The files contain the edges of the network, not the distances. [data_loader.py](data_loader.py) calculates the shortest paths with Floyd's algorithm. Some edges are listed more than once with different lengths. As OR-Library asks, the last one counts.

## Run it

```bash
uv run python or_library/uncapacitated_p_median/gamspy_model.py         # pmed1
uv run python or_library/uncapacitated_p_median/gamspy_model.py pmed10
```

Both need a full license.

[instances.csv](instances.csv) lists all 40 instances. They have 100 to 900 vertices.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality.

| Instance | Vertices | Medians | Variables | Constraints | Total distance | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `pmed1` | 100 | 5 | 10,100 | 10,101 | 5,819 | 5,819 [1] | Published |
| `pmed5` | 100 | 33 | 10,100 | 10,101 | 1,355 | 1,355 [1] | Published |
| `pmed10` | 200 | 67 | 40,200 | 40,201 | 1,255 | 1,255 [1] | Published |
| `pmed40` | 900 | 90 | 810,900 | 810,901 | 5,128 | 5,128 [1] | Published |

## Source

- **Instances:** [OR-Library, uncapacitated p-median](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/pmedinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** J. E. Beasley, ["A note on solving large p-median problems"](https://doi.org/10.1016/0377-2217(85)90040-2), *European Journal of Operational Research* 21(2) (1985), 270–273.
- **Formulation:** C. S. ReVelle and R. W. Swain, ["Central Facilities Location"](https://doi.org/10.1111/j.1538-4632.1970.tb00142.x), *Geographical Analysis* 2(1) (1970), 30–42.

References:

1. OR-Library, [optimal values](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/pmedopt.txt).
