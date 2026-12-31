# Bipartite crossing minimization

A graph has two layers of nodes, and each edge connects a node in the top layer with a node in the bottom layer. Order the nodes of both layers so that the fewest edges cross in a drawing with straight lines.

These are the instances `edgecross` of MINLPLib [1]. They are from a paper by Buchheim, Wiegele and Zheng [2] and are also in the POLIP collection [3].

## Formulation

**Sets**

- $`N`$: nodes of a layer. Both layers have the same number.
- $`\ell \in \{T, B\}`$: top and bottom layer (`layer` in the code)
- $`E \subseteq N \times N`$: edges, as a node in the top layer and a node in the bottom layer (`edge`)

**Variables**

- $`x^\ell_{ij} \in \{0, 1\}`$, for $`i \ne j`$: 1 if node $`i`$ is to the left of node $`j`$ (`before`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{\substack{(i,p) \in E,\ (j,q) \in E \\ i \ne j,\ p \ne q}} x^T_{ij} x^B_{qp} \\
\text{s.t.} \quad & x^\ell_{ij} + x^\ell_{ji} = 1 && \forall \ell,\ i < j \\
& x^\ell_{ij} + x^\ell_{jk} + x^\ell_{ki} \le 2 && \forall \ell,\ i < j,\ i < k,\ j \ne k
\end{aligned}
```

Two edges cross if one of them starts further left in the top layer and ends further right in the bottom layer. The objective counts these pairs. Edges with a common node never cross. The first constraint says that one of two nodes is on the left. The second one rules out cycles, where each of three nodes is to the left of the next one. Together, they allow exactly the possible orders.

The objective isn't convex. All its variables are binary, so CPLEX can turn the products into linear constraints and still prove that a solution is optimal.

## Run it

```bash
uv run python minlplib/crossing_minimization/gamspy_model.py                    # edgecross10-010
uv run python minlplib/crossing_minimization/gamspy_model.py edgecross20-040
```

The first one fits the demo license, and the second one needs a full license.

There is no `instances.csv`. The edges are in [data/edges.csv](data/edges.csv), and the number of nodes is in [data_loader.py](data_loader.py).

## Results

CPLEX proved that these solutions are optimal.

| Instance | Nodes in a layer | Edges | Variables | Constraints | Crossings | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `edgecross10-010` | 10 | 10 | 180 | 570 | 1 | 1 [1] | Published |
| `edgecross20-040` | 20 | 40 | 760 | 4,940 | 57 | 57 [1] | Published |

MINLPLib has more instances. Those with more edges are much harder. For `edgecross24-115`, it only lists a lower bound of 1,352.16 and a best value of 1,394.

## Source

- **Problem:** Buchheim, Wiegele and Zheng [2] and the description on POLIP [3].
- **Data:** the instances [`bip_cross_min.10.10.10.1`](https://polip.zib.de/quadratic_linear_ordering/bip_cross_min.10.10.10.1.php) and [`bip_cross_min.20.20.40.1`](https://polip.zib.de/quadratic_linear_ordering/bip_cross_min.20.20.40.1.php) on POLIP, which states no license. Only the edges are used here.

References:

1. MINLPLib, instances [`edgecross10-010`](https://www.minlplib.org/edgecross10-010.html) and [`edgecross20-040`](https://www.minlplib.org/edgecross20-040.html).
2. C. Buchheim, A. Wiegele and L. Zheng, "Exact Algorithms for the Quadratic Linear Ordering Problem", *INFORMS Journal on Computing* 22, 1 (2010), pages 168-177.
3. [POLIP, Library for Polynomially Constrained Mixed-Integer Programming](https://polip.zib.de/).
