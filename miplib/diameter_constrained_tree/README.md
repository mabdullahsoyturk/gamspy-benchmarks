# Diameter-constrained minimum spanning tree

Choose edges of a graph that connect all vertices without a cycle, at the smallest cost. No path in this tree can have more than $`D`$ edges.

The instances are from the MiniZinc benchmarks, and MIPLIB has some of them [1, 2].

## Formulation

A tree with a diameter of at most $`D`$ has a center. All vertices are at most $`\lfloor D / 2 \rfloor`$ edges away from it. The center is one vertex if $`D`$ is even, and one edge if $`D`$ is odd.

**Sets**

- $`I`$: vertices
- $`E`$: edges $`(i, j)`$, each only in one direction (`edge` in the code)
- $`A`$: arcs, which are both directions of all edges (`arc`)
- $`L = \{0, \dots, \lfloor D / 2 \rfloor\}`$: depths. The center has the depth 0 (`d`).

**Parameters**

- $`c_{ij}`$: cost of the edge, the same for both directions (`cost`)

**Variables**

- $`y_{il} \in \{0, 1\}`$: 1 if the vertex has this depth (`depth`)
- $`x_{ijl} \in \{0, 1\}`$ for $`(i, j) \in A`$, $`l \ge 1`$: 1 if vertex $`j`$ has the depth $`l`$ and is connected to vertex $`i`$ above it (`parent`)
- $`z_{ij} \in \{0, 1\}`$ for $`(i, j) \in E`$: 1 if this edge is the center, only if $`D`$ is odd (`middle`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i,j) \in A} \sum_{l \ge 1} c_{ij} x_{ijl} + \sum_{(i,j) \in E} c_{ij} z_{ij} \\
\text{s.t.} \quad & \sum_{l \in L} y_{il} = 1 && \forall i \\
& \sum_{i : (i,j) \in A} x_{ijl} = y_{jl} && \forall j,\ l \ge 1 \\
& x_{ijl} \le y_{i,l-1} && \forall (i, j) \in A,\ l \ge 1 \\
& \sum_{i \in I} y_{i0} = 1 + (D \bmod 2) \\
& \sum_{(i,j) \in E} z_{ij} = 1 && \text{if } D \text{ is odd} \\
& \sum_{j : (k,j) \in E} z_{kj} + \sum_{i : (i,k) \in E} z_{ik} = y_{k0} && \forall k, \text{ if } D \text{ is odd}
\end{aligned}
```

The constraints say, in order:

1. Each vertex has one depth.
2. Each vertex outside of the center is connected to one vertex above it.
3. This vertex is one level higher.
4. The center has one or two vertices.
5. For an odd diameter, one edge is the center.
6. Its two ends are the vertices with the depth 0.

The fifth constraint follows from the fourth and the sixth one: the sum of the sixth one over all vertices counts each center edge twice.

## Run it

```bash
uv run python miplib/diameter_constrained_tree/gamspy_model.py                  # s_v20_a50_d5
uv run python miplib/diameter_constrained_tree/gamspy_model.py c_v20_a190_d5
```

A name has the number of vertices, edges and the diameter. `c` is a complete graph, and `s` one with fewer edges. All instances below fit the demo license. The code downloads them when they are first used, except for `s_v20_a50_d5`.

## Results

CPLEX proved all these results.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `s_v20_a50_d5` | 310 | 282 | 381 | 381 | Proven |
| `s_v40_a100_d7` | 860 | 802 | 667 | 667 | Proven |
| `c_v20_a190_d9` | 1,810 | 1,642 | 327 | 327 | Proven |
| `c_v20_a190_d5` | 1,010 | 842 | 414 | 414 [1] | Published |
| `s_v40_a100_d5` | 620 | 562 | 729 | 729 [1] | Published |

MIPLIB calls the last two `diameterc-mstc-v20a190d5i` and `diameterc-msts-v40a100d5i`. There they have 10,613 and 14,629 variables, because they come from a model for other solvers that was translated automatically.

## Source

- **Problem and data:** the problem `diameterc-mst` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/diameterc-mst) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all instances.

References:

1. MIPLIB 2017, instances [`diameterc-mstc-v20a190d5i`](https://miplib.zib.de/instance_details_diameterc-mstc-v20a190d5i.html) and [`diameterc-msts-v40a100d5i`](https://miplib.zib.de/instance_details_diameterc-msts-v40a100d5i.html).
2. MiniZinc benchmarks, problem `diameterc-mst`.
