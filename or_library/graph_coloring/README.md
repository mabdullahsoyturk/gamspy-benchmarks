# Graph coloring

Give each node of a graph a color, so that nodes connected by an edge have different colors. Use as few colors as possible. For example, the nodes can be exams, with an edge between two exams if a student takes both. The colors are then time slots.

## Formulation

All nodes with the same color form a group without any edges inside it, also called an independent set. The model picks groups from a list and gives each picked group its own color. It is enough to list the groups that can't be extended with another node. This turns graph coloring into [set covering](../set_covering/README.md).

**Sets**

- $`i \in I`$: nodes
- $`s \in S`$: groups of nodes that have no edges between them and can't be extended
- $`S_i \subseteq S`$: groups that contain node $`i`$ (`contains` in the code)

**Variables**

- $`x_s \in \{0, 1\}`$: 1 if group $`s`$ gets a color of its own (`use` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{s \in S} x_s \\
\text{s.t.} \quad & \sum_{s \in S_i} x_s \ge 1 && \forall i \in I \\
& x_s \in \{0, 1\} && \forall s \in S
\end{aligned}
```

The constraint allows a node to be in several picked groups. It then gets the color of any one of them.

The list of groups comes from [data_loader.py](data_loader.py), which finds them with the Bron–Kerbosch algorithm.

### Why not one variable per node and color?

The more common model has a binary variable for each combination of node and color, and a constraint for each edge and color. It doesn't need a list of groups, but it is hard to solve: exchanging two colors gives a different solution with the same value, and the solver has to rule out all of these. With this model, CPLEX found colorings for `gcol1` but was far from proving the optimum. With the list of groups, it proves the optimum for `gcol1` and for most of the other graphs of this size.

## Run it

```bash
uv run python or_library/graph_coloring/gamspy_model.py          # gcol3
uv run python or_library/graph_coloring/gamspy_model.py gcol2
```

Both need a full license, because the list has about 16,000 groups and the demo license allows 2,000 variables.

[instances.csv](instances.csv) lists all 30 instances. In all of them, about half of the pairs of nodes are connected. `gcol1` to `gcol20` have 100 nodes. `gcol21` to `gcol30` have 300 nodes, and a random graph like that has more than 4 million groups on average. That is too many for this model, so it is only practical for the first 20. Some of those also take a long time to solve to proven optimality, such as `gcol5`.

## Results

CPLEX, GAMSPy's default solver for this model, solved both instances to proven optimality.

| Instance | Nodes | Edges | Variables | Constraints | Colors | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `gcol2` | 100 | 2,487 | 16,008 | 100 | 15 | 15 | Proven |
| `gcol3` | 100 | 2,482 | 16,483 | 100 | 15 | 15 | Proven |

OR-Library doesn't list the lowest number of colors, so these values come from our own solves.

## Source

- **Instances:** [OR-Library, graph colouring](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/colourinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by B. Dowsland.
- **Origin:** C. Fleurent and J. A. Ferland, ["Genetic and Hybrid Algorithms for Graph Coloring"](https://doi.org/10.1007/BF02125407), *Annals of Operations Research* 63 (1996), 437–461.
- **Formulation:** A. Mehrotra and M. A. Trick, ["A Column Generation Approach for Graph Coloring"](https://doi.org/10.1287/ijoc.8.4.344), *INFORMS Journal on Computing* 8 (1996), 344–354.
