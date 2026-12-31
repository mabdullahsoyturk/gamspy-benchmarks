# Treewidth of a graph

Remove the vertices of a graph one by one. When a vertex is removed, all its neighbors get an edge between each other. Find an order in which the largest number of neighbors at such a moment is as small as possible. This number is the treewidth of the graph.

The treewidth says how much a graph is like a tree: a tree has treewidth 1, and a complete graph with $`n`$ vertices has treewidth $`n - 1`$. Many hard problems are easy on graphs with a small treewidth. A. Koster submitted the graph `myciel4` to MIPLIB [1].

## Formulation

**Sets**

- $`V`$: vertices
- $`E`$: edges

**Variables**

- $`x_{ij} \in \{0, 1\}`$ for $`i \ne j`$: 1 if $`i`$ is removed before $`j`$ (`before` in the code)
- $`y_{ij} \in \{0, 1\}`$ for $`i \ne j`$: 1 if $`i`$ and $`j`$ have an edge when $`i`$ is removed, and $`j`$ is still there (`arc`)
- $`w \ge 0`$: treewidth (`width`)

**Model**

```math
\begin{aligned}
\min \quad & w \\
\text{s.t.} \quad & x_{ij} + x_{ji} = 1 && \forall i < j \\
& x_{ij} + x_{jk} + x_{ki} \le 2 && \forall i < j,\ i < k,\ j \ne k \\
& y_{ij} \le x_{ij} && \forall i \ne j \\
& y_{ij} + y_{ji} = 1 && \forall (i, j) \in E \\
& y_{jk} + y_{kj} \ge y_{ij} + y_{ik} - 1 && \forall j < k,\ i \ne j, k \\
& \sum_{j \ne i} y_{ij} \le w && \forall i
\end{aligned}
```

The constraints say, in order:

1. One of two vertices is removed first.
2. Three vertices are not in a circle, so the variables describe an order.
3. An edge goes from the vertex that is removed first to the later one.
4. All edges of the graph are there.
5. If $`i`$ is removed and has the neighbors $`j`$ and $`k`$, these two get an edge.
6. The width is at least the number of neighbors of each vertex when it is removed.

## Run it

```bash
uv run python miplib/treewidth/gamspy_model.py           # myciel3
uv run python miplib/treewidth/gamspy_model.py myciel4
```

The instance `myciel3` fits the demo license. `myciel4` has too many constraints for it.

## Results

| Instance | Vertices | Edges | Variables | Constraints | Width | Lower bound | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `myciel3` | 11 | 20 | 221 | 1,021 | 5 | 5 | 5 | Computed |
| `myciel4` | 23 | 71 | 1,013 | 9,708 | 10 | 6 | 10 [1] | Published |

The value of `myciel3` comes from a recursion over all sets of vertices, which is in the test. MIPLIB lists `myciel4` as hard. CPLEX had a time limit of 30 minutes for it. It found the published value, but didn't prove it. A treewidth is a whole number, so the bound 5.9 is rounded up.

## Source

- **Problem:** the instance of A. Koster in MIPLIB [1].
- **Data:** the graphs are from the [DIMACS collection](https://mat.tepper.cmu.edu/COLOR/instances.html) of M. Trick. The code builds them from their definition [2], so there is no `instances.csv`. The edges are the same as in the files of the collection.

References:

1. MIPLIB 2017, instance [`tw-myciel4`](https://miplib.zib.de/instance_details_tw-myciel4.html).
2. J. Mycielski, "Sur le coloriage des graphes", *Colloquium Mathematicum*, vol. 3, no. 2, pp. 161-162, 1955.
