# Graph partitioning

The edges of a graph have weights. Split the nodes into a given number of parts so that the edges inside the parts have the least total weight. Weights can be negative, and these edges should be inside a part.

These are the instances `graphpart` and `nemhaus` of MINLPLib [1]. `graphpart` is from the POLIP collection [2]. In `nemhaus`, activities are assigned to facilities, and two activities cost something if they are at the same facility. It is from a paper by Carlson and Nemhauser [3] and is also in the GAMS Model Library.

## Formulation

**Sets**

- $`N`$: nodes
- $`E`$: edges $`\{i, j\}`$ (`edge` in the code)
- $`P`$: parts

**Parameters**

- $`w_{ij}`$: weight of an edge (`weight`)

**Variables**

- $`x_{ip} \in \{0, 1\}`$: 1 if the node is in the part (`chosen`)
- $`y_{ij} \in [0, 1]`$: 1 if both ends of the edge are in the same part (`inside`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{\{i, j\} \in E} w_{ij} y_{ij} \\
\text{s.t.} \quad & \sum_{p \in P} x_{ip} = 1 && \forall i \in N \\
& y_{ij} \ge x_{ip} + x_{jp} - 1 && \forall \{i, j\} \in E,\ p \in P \\
& y_{ij} \le 1 - | x_{ip} - x_{jp} | && \forall \{i, j\} \in E,\ p \in P
\end{aligned}
```

The constraints say, in order:

1. Each node is in one part.
2. If both ends are in the same part, the edge is inside.
3. If only one end is in a part, the edge isn't inside. The code has two linear constraints for this. It matters for edges with a negative weight.

For `graphpart`, MINLPLib has a model with products of binary variables. All parts are the same, so the first node is always in the first part.

## Run it

```bash
uv run python minlplib/graph_partitioning/gamspy_model.py               # graphpart_2g-0044-1601
uv run python minlplib/graph_partitioning/gamspy_model.py nemhaus 4     # with 4 parts
```

All instances below fit the demo license.

There is no `instances.csv`. The edges are in [data/edges.csv](data/edges.csv), and the number of parts is in [data_loader.py](data_loader.py).

## Results

GAMSPy's default solver, CPLEX, proved that all these solutions are optimal. All weights are whole numbers, so a gap below 1 is enough.

| Instance | Nodes | Edges | Parts | Variables | Constraints | Weight | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `nemhaus` | 5 | 9 | 1 | 14 | 32 | 31 | 31 [1] | Published |
| `nemhaus` | 5 | 9 | 4 | 29 | 113 | 0 | 0 [4] | Published |
| `graphpart_2g-0044-1601` | 16 | 32 | 3 | 80 | 304 | -954,077 | -954,077 [1] | Published |
| `graphpart_2g-1010-0824` | 100 | 200 | 3 | 500 | 1,900 | -7,024,864 | -7,024,864 [1] | Published |
| `graphpart_3g-0444-0444` | 64 | 192 | 3 | 384 | 1,792 | -7,603,756 | -7,603,756 [1] | Published |
| `graphpart_clique-20` | 20 | 190 | 3 | 250 | 1,730 | 147 | 147 [1] | Published |

On MINLPLib, `nemhaus` only has one part, so its solution is trivial. The source also solves it with more parts. MINLPLib has larger instances up to `graphpart_clique-70`, for which it lists a lower bound of 4,925 and a best value of 6,348.

## Source

- **Problem:** Carlson and Nemhauser [3] and the description on POLIP [2].
- **Data:** the files [`data_2g_44_1601`](https://polip.zib.de/graphpart/data_2g_44_1601.dimacs.php), `data_2g_1010_824`, `data_3g_444_444` and `data_clique_20` on POLIP, which states no license. The first one is by Ghaddar, Anjos and Liers. The data of `nemhaus` is from the model [`nemhaus`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_nemhaus.html) in the GAMS Model Library, © GAMS Development Corporation, whose page states no license for the data. Only the edges and weights are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instances [`nemhaus`](https://www.minlplib.org/nemhaus.html), [`graphpart_2g-0044-1601`](https://www.minlplib.org/graphpart_2g-0044-1601.html) and others.
2. [POLIP, Library for Polynomially Constrained Mixed-Integer Programming](https://polip.zib.de/).
3. R. C. Carlson and G. L. Nemhauser, "Scheduling to Minimize Interaction Cost", *Operations Research* 14, 1 (1966), pages 52-58.
4. GAMS Model Library, comment in the model [`nemhaus`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_nemhaus.html).
