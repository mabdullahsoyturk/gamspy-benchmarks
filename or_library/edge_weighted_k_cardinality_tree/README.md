# Edge-weighted k-cardinality tree

We have a graph, and each edge has a weight. Choose exactly $`k`$ edges that form a tree, so that their total weight is as small as possible. For example, the edges could be roads or pipelines, and we only want to connect the best $`k + 1`$ places.

- **Tree:** the chosen edges are connected and have no circles. So a tree with $`k`$ edges has $`k + 1`$ nodes.
- **Choice of nodes:** the tree doesn't have to reach all nodes. This makes the problem hard: with all nodes, it would be the minimal spanning tree problem, which is easy to solve.

## Formulation

The model chooses a node of the tree as the root. So each edge of the tree has a direction, away from the root.

**Sets**

- $`i, j \in V`$: nodes (`i` and `j` in the code)
- $`A`$: arcs, which are both directions $`(i, j)`$ and $`(j, i)`$ of each edge (`arc` in the code)

**Parameters**

- $`w_{ij}`$: weight of the edge between $`i`$ and $`j`$ (`weight` in the code)
- $`k`$: number of edges in the tree (`data.size` in the code)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the tree goes from $`i`$ to $`j`$ (`use` in the code)
- $`r_i \in \{0, 1\}`$: 1 if node $`i`$ is the root (`root` in the code)
- $`y_i \in \{0, 1\}`$: 1 if node $`i`$ is in the tree (`inside` in the code)
- $`f_{ij} \ge 0`$: flow from $`i`$ to $`j`$ (`flow` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j) \in A} w_{ij} x_{ij} \\
\text{s.t.}\quad & \sum_{i \in V} r_i = 1 \\
& \sum_{(i,j) \in A} x_{ij} = k \\
& \sum_{i : (i,j) \in A} x_{ij} + r_j = y_j && j \in V \\
& \sum_{i : (i,j) \in A} f_{ij} + (k + 1)\, r_j = \sum_{i : (j,i) \in A} f_{ji} + y_j && j \in V \\
& f_{ij} \le k\, x_{ij} && (i,j) \in A \\
& x_{ij} + x_{ji} \le y_i && (i,j) \in A \\
& \sum_{j \in V : j > i} r_j \le 1 - y_i && i \in V
\end{aligned}
```

- **Tree:** there is one root and there are $`k`$ edges. Exactly one edge leads to each node of the tree, except for the root.
- **Connected:** the root gets $`k + 1`$ units of flow, and each node of the tree keeps one of them. Flow only uses edges of the tree. So each node of the tree can be reached from the root, and circles without the root aren't possible.
- **Help for the solver:** the last two constraints aren't necessary, but the solver is often much faster with them. The first says that an edge has only one direction, and that both of its ends are in the tree. The second says that the root is the node of the tree with the lowest number. Otherwise, the same tree would appear once for each of its nodes. Some of the other constraints also follow from each other, but the model is easier to read with all of them.

## Run it

```bash
uv run python or_library/edge_weighted_k_cardinality_tree/gamspy_model.py                  # example-6
uv run python or_library/edge_weighted_k_cardinality_tree/gamspy_model.py g25-4-01-20      # a graph with 25 nodes
uv run python or_library/edge_weighted_k_cardinality_tree/gamspy_model.py g25-4-01-10      # the same graph with 10 edges
uv run python or_library/edge_weighted_k_cardinality_tree/gamspy_model.py steinc5-250      # a graph with 500 nodes
```

The last number in a name is $`k`$. `example-6` and `g25-4-01-20` fit the demo license, but `steinc5-250` doesn't. [example](data/example.dat) is a small graph that we made up. The code downloads the others when they are first used.

## Data

OR-Library describes this problem, but has no instances. It only has a link to KCTLIB, which isn't online anymore. We use [a copy of its graphs on GitHub](https://github.com/jcj59/kMST/tree/9b241450d691bd877c3cc6361af6393dc12b5901), with 51 graphs that have 25 to 2,500 nodes. The large random graphs of KCTLIB with 500 to 5,000 nodes aren't in this copy.

| Graphs | Nodes | Type |
|---|---|---|
| `g25` to `g1000` | 25 to 1,000 | almost all nodes have four edges |
| `bb15x15` to `bb100x10` | 225 to 2,500 | grids, for example with 15 rows and 15 columns |
| `steinc5` to `steine5`, `le450_15a` | 450 to 2,500 | from other problems, with new weights |

`steinc5` and the similar names are graphs from OR-Library's Steiner problems. But KCTLIB has other weights for them, so the files in OR-Library give other results.

## Results

CPLEX, GAMSPy's default solver for this model, solved all problems in this table to proven optimality. The published optimal values come from [1].

| Problem | Nodes | Edges | $`k`$ | Variables | Constraints | Total weight | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `example-6` | 12 | 20 | 6 | 104 | 118 | 89 | 89 | Proven |
| `g25-4-01-20` | 25 | 50 | 20 | 250 | 277 | 219 | 219 | Published |
| `steinc5-250` | 500 | 625 | 250 | 3,500 | 4,002 | 5,942 | 5,942 | Published |
| `bb45x5_1-80` | 225 | 400 | 80 | 2,050 | 2,277 | 1,551 | 1,551 | Published |
| `g400-4-01-200` | 400 | 800 | 200 | 4,000 | 4,402 | 4,086 | 4,086 | Published |
| `bb33x33_1-300` | 1,089 | 2,112 | 300 | 10,626 | 11,717 | 5,088 | 5,088 | Published |

For `example-6`, the tests get the same weight with a separate method that tries all ways to choose the edges.

## Source

- **Definition:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/ktreeinfo.html)
- **Instances:** KCTLIB by C. Blum and M. J. Blesa (2003), from the copy above. It doesn't state a license.
- **Formulation:** our own.

References:

1. M. Chimani, M. Kandyba, I. Ljubić and P. Mutzel, ["Obtaining Optimal k-Cardinality Trees Fast"](https://doi.org/10.1145/1498698.1537600), *ACM Journal of Experimental Algorithmics* 14 (2009). The optimal values are on [their website](https://tcs.uni-osnabrueck.de/research/kct).
