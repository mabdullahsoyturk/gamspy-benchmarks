# Resource-constrained shortest path

Find the cheapest path from the first node of a network to the last one. Each arc has a cost, and it also uses some amount of one or more resources, such as time or fuel. The whole path can't use more of a resource than its limit.

- **Without limits:** this is the shortest path problem, which is easy to solve. One limit is enough to make it hard.
- **No solution:** if the limits are too tight, there is no path at all.

## Formulation

**Sets**

- $`i, j \in N`$: nodes. The path goes from node 1 to node $`n`$.
- $`A`$: arcs from $`i`$ to $`j`$ (`arc` in the code)
- $`r \in R`$: resources

**Parameters**

- $`c_{ij} \ge 0`$: cost of the arc from $`i`$ to $`j`$ (`cost` in the code)
- $`a_{ijr} \ge 0`$: amount of resource $`r`$ that this arc uses (`need` in the code)
- $`L_r`$: limit of resource $`r`$ (`limit` in the code)
- $`b_i`$: 1 for node 1, −1 for node $`n`$, and 0 for all others (`balance` in the code)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the path goes from $`i`$ to $`j`$ (`use` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j) \in A} c_{ij} x_{ij} \\
\text{s.t.}\quad & \sum_{j : (i,j) \in A} x_{ij} - \sum_{j : (j,i) \in A} x_{ji} = b_i && i \in N \\
& \sum_{(i,j) \in A} a_{ijr} x_{ij} \le L_r && r \in R
\end{aligned}
```

- **Path:** the path leaves node 1 and ends at node $`n`$. It leaves every other node as often as it enters it.
- **Limits:** all arcs on the path together respect the limit of each resource.

The first constraint also allows circles, on the path or apart from it. But they would never help, because they only add costs and use more resources. In all problems here, each circle has a positive cost.

## Run it

```bash
uv run python or_library/resource_constrained_shortest_path/gamspy_model.py            # rcsp1
uv run python or_library/resource_constrained_shortest_path/gamspy_model.py rcsp16     # ten resources
uv run python or_library/resource_constrained_shortest_path/gamspy_model.py rcsp21     # 500 nodes
```

The problems up to `rcsp8`, and also `rcsp11`, `rcsp12`, `rcsp15` and `rcsp16`, fit the demo license. The others don't.

## Data

There are 24 problems with 100 to 500 nodes, 955 to 4,978 arcs, and one or ten resources. The format also has lower limits, and amounts that the nodes use. But these are zero in all problems, so the model leaves them out, and our code rejects files with other values.

## Results

CPLEX, GAMSPy's default solver for this model, solved all 24 problems to proven optimality, each in a few seconds at most. The optimal values are in the paper below, which isn't freely available. Instead, we compared all results with a second method, a label algorithm in the tests. It gives the same costs.

| Problem | Nodes | Arcs | Resources | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `rcsp1` | 100 | 955 | 1 | 955 | 101 | 131 | 131 | Proven |
| `rcsp2` | 100 | 955 | 1 | 955 | 101 | 131 | 131 | Proven |
| `rcsp3` | 100 | 959 | 1 | 959 | 101 | 2 | 2 | Proven |
| `rcsp4` | 100 | 959 | 1 | 959 | 101 | 2 | 2 | Proven |
| `rcsp5` | 100 | 990 | 10 | 990 | 110 | 100 | 100 | Proven |
| `rcsp6` | 100 | 990 | 10 | 990 | 110 | 100 | 100 | Proven |
| `rcsp7` | 100 | 999 | 10 | 999 | 110 | 6 | 6 | Proven |
| `rcsp8` | 100 | 999 | 10 | 999 | 110 | 14 | 14 | Proven |
| `rcsp9` | 200 | 2,040 | 1 | 2,040 | 201 | 420 | 420 | Proven |
| `rcsp10` | 200 | 2,040 | 1 | 2,040 | 201 | 420 | 420 | Proven |
| `rcsp11` | 200 | 1,971 | 1 | 1,971 | 201 | 6 | 6 | Proven |
| `rcsp12` | 200 | 1,971 | 1 | 1,971 | 201 | 6 | 6 | Proven |
| `rcsp13` | 200 | 2,080 | 10 | 2,080 | 210 | 448 | 448 | Proven |
| `rcsp14` | 200 | 2,080 | 10 | 2,080 | 210 | no solution | no solution | Proven |
| `rcsp15` | 200 | 1,960 | 10 | 1,960 | 210 | 9 | 9 | Proven |
| `rcsp16` | 200 | 1,960 | 10 | 1,960 | 210 | 17 | 17 | Proven |
| `rcsp17` | 500 | 4,858 | 1 | 4,858 | 501 | 652 | 652 | Proven |
| `rcsp18` | 500 | 4,858 | 1 | 4,858 | 501 | 652 | 652 | Proven |
| `rcsp19` | 500 | 4,978 | 1 | 4,978 | 501 | 6 | 6 | Proven |
| `rcsp20` | 500 | 4,978 | 1 | 4,978 | 501 | 6 | 6 | Proven |
| `rcsp21` | 500 | 4,847 | 10 | 4,847 | 510 | 858 | 858 | Proven |
| `rcsp22` | 500 | 4,847 | 10 | 4,847 | 510 | 858 | 858 | Proven |
| `rcsp23` | 500 | 4,868 | 10 | 4,868 | 510 | 4 | 4 | Proven |
| `rcsp24` | 500 | 4,868 | 10 | 4,868 | 510 | 5 | 5 | Proven |

`rcsp14` has no solution: no path respects all ten limits.

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/rcspinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** J. E. Beasley and N. Christofides, ["An algorithm for the resource constrained shortest path problem"](https://doi.org/10.1002/net.3230190402), *Networks* 19(4) (1989), 379–394.
- **Formulation:** the usual model for this problem.
