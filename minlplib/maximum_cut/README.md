# Maximum cut

The edges of a graph have weights. Split the nodes into two parts so that the edges between the parts have the largest total weight. Weights can be negative, and these edges should stay inside a part.

These are the instances `toroidal` of MINLPLib [1], which are from the Biq Mac library [2], and a smaller one from the same library. Their graphs are grids in two or three dimensions whose opposite sides are connected. They come from physics, where the best cut gives the state of a magnetic material with the least energy.

## Formulation

**Sets**

- $`N`$: nodes
- $`E`$: edges $`\{i, j\}`$. The code has two sets `first` and `second` for the two ends.
- $`S`$: squares, which are cycles of four edges (`in_square` in the code)

**Parameters**

- $`w_e`$: weight of an edge (`weight`)

**Variables**

- $`x_i \in \{0, 1\}`$: 1 if the node is in the second part (`part`)
- $`y_e \in [0, 1]`$: 1 if the edge is cut (`cut`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{e \in E} w_e y_e \\
\text{s.t.} \quad & |x_i - x_j| \le y_e \le \min \{ x_i + x_j,\ 2 - x_i - x_j \} && \forall e = \{i, j\} \in E \\
& y_e \le \sum_{f \in s \setminus \{e\}} y_f \le 2 + y_e && \forall s \in S,\ e \in s
\end{aligned}
```

The constraints say, in order:

1. An edge is cut if its ends are in different parts. The code has four linear constraints for this.
2. On the way around a square, the part changes an even number of times. So an edge can't be the only one that is cut, or the only one that isn't.

The second constraint follows from the first one if $`x`$ is binary. But it makes the linear relaxation much stronger, and without it the solver can't prove the optimum of the large instances in reasonable time. Barahona and Mahjoub [3] describe it for cycles of any length.

MINLPLib has a model with products of binary variables and without constraints. Swapping the two parts doesn't change the cut, so the first node is always in the first part.

## Run it

```bash
uv run python minlplib/maximum_cut/gamspy_model.py                       # t2g10_5555
uv run python minlplib/maximum_cut/gamspy_model.py toroidal3g7_6666
```

`t2g10_5555` fits the demo license. The others need a full license.

There is no `instances.csv`. The edges are in [data/edges.csv](data/edges.csv).

## Results

GAMSPy's default solver, CPLEX, proved that all these solutions are optimal. All weights are whole numbers, so a gap below 1 is enough.

| Instance | Nodes | Edges | Variables | Constraints | Weight of the cut | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `t2g10_5555` | 100 | 200 | 300 | 1,600 | 6,049,461 | 6,049,461 [2] | Published |
| `toroidal2g20_5555` | 400 | 800 | 1,200 | 6,400 | 24,838,942 | 24,838,942 [1] | Published |
| `toroidal3g7_6666` | 343 | 1,029 | 1,372 | 12,348 | 33,611,981 | 33,611,981 [1] | Published |

The tests don't solve `toroidal3g7_6666`, because it takes much longer than the others.

## Source

- **Problem:** Barahona and Mahjoub [3].
- **Data:** the files `t2g10_5555`, `t2g20_5555` and `t3g7_6666` of the [Biq Mac library](https://biqmac.aau.at/biqmaclib.html) [2], which states no license. They are by Liers [4]. Only the edges and weights are used here.

References:

1. MINLPLib, instances [`toroidal2g20_5555`](https://www.minlplib.org/toroidal2g20_5555.html) and [`toroidal3g7_6666`](https://www.minlplib.org/toroidal3g7_6666.html).
2. A. Wiegele, ["Biq Mac Library – A collection of Max-Cut and quadratic 0-1 programming instances of medium size"](https://biqmac.aau.at/biqmaclib.pdf) (2007).
3. F. Barahona and A. R. Mahjoub, "On the cut polytope", *Mathematical Programming* 36, 2 (1986), pages 157-173.
4. F. Liers, "Contributions to Determining Exact Ground-States of Ising Spin-Glasses and to their Physics", PhD thesis, Universität zu Köln (2004).
