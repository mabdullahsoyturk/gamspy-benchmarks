# p-hub median

Goods, letters or passengers travel between the nodes of a network. Choose $`p`$ nodes as hubs. All flow goes from its origin to a hub, then possibly to a second hub, and from there to its destination. Transport between hubs is cheaper, because it can be combined. Minimize the total transport cost.

There are two versions of the problem:

- **Single allocation:** each node sends and receives all of its flow through one hub.
- **Multiple allocation:** each node can use several hubs.

## Formulation

**Sets**

- $`i, j \in N`$: nodes
- $`k, l \in N`$: the same nodes, as possible hubs

**Parameters**

- $`w_{ij}`$: flow from node $`i`$ to node $`j`$ (`flow` in the code)
- $`O_i = \sum_j w_{ij}`$ and $`D_i = \sum_j w_{ji}`$: total flow from and to node $`i`$ (`sent` and `received` in the code)
- $`d_{ij}`$: distance between the nodes $`i`$ and $`j`$ (`distance` in the code)
- $`\chi`$, $`\alpha`$, $`\delta`$: cost for each unit of flow and distance from a node to a hub, between hubs, and from a hub to a node (`collection_cost`, `transfer_cost` and `distribution_cost` in the code)
- $`p`$: number of hubs (`data.p` in the code)

In both models, $`y_{ikl} \ge 0`$ is the flow that comes from node $`i`$ and goes from hub $`k`$ to hub $`l`$ (`transfer` in the code).

### Single allocation

**Variables**

- $`x_{ik} \in \{0, 1\}`$: 1 if node $`i`$ uses hub $`k`$. Node $`k`$ is a hub if $`x_{kk} = 1`$ (`assign` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i, k \in N} d_{ik} (\chi O_i + \delta D_i) x_{ik} + \sum_{i, k, l \in N} \alpha d_{kl} y_{ikl} \\
\text{s.t.} \quad & \sum_{k \in N} x_{ik} = 1 && \forall i \in N \\
& x_{ik} \le x_{kk} && \forall i, k \in N \\
& \sum_{k \in N} x_{kk} = p \\
& O_i x_{ik} + \sum_{l \in N} y_{ilk} = \sum_{j \in N} w_{ij} x_{jk} + \sum_{l \in N} y_{ikl} && \forall i, k \in N \\
& x_{ik} \in \{0, 1\},\ y_{ikl} \ge 0
\end{aligned}
```

The last constraint follows the flow that comes from node $`i`$. What enters the hubs at $`k`$ must also leave them. It enters at $`k`$ from the node itself or from another hub, and leaves to the nodes that use hub $`k`$ or to another hub.

### Multiple allocation

**Variables**

- $`h_k \in \{0, 1\}`$: 1 if node $`k`$ is a hub (`hub` in the code)
- $`z_{ik} \ge 0`$: flow from node $`i`$ to hub $`k`$ (`collect` in the code)
- $`v_{ilj} \ge 0`$: flow that comes from node $`i`$ and goes from hub $`l`$ to node $`j`$ (`distribute` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i, k \in N} \chi d_{ik} z_{ik} + \sum_{i, k, l \in N} \alpha d_{kl} y_{ikl} + \sum_{i, l, j \in N} \delta d_{lj} v_{ilj} \\
\text{s.t.} \quad & \sum_{k \in N} h_k = p \\
& \sum_{k \in N} z_{ik} = O_i && \forall i \in N \\
& \sum_{l \in N} v_{ilj} = w_{ij} && \forall i, j \in N \\
& z_{ik} + \sum_{l \in N} y_{ilk} = \sum_{l \in N} y_{ikl} + \sum_{j \in N} v_{ikj} && \forall i, k \in N \\
& z_{ik} \le O_i h_k && \forall i, k \in N \\
& v_{ilj} \le w_{ij} h_l && \forall i, l, j \in N \\
& h_k \in \{0, 1\},\ y_{ikl}, z_{ik}, v_{ilj} \ge 0
\end{aligned}
```

The constraints say that all flow is collected and distributed, that what enters a hub also leaves it, and that flow is only collected and distributed at hubs.

## Run it

```bash
uv run python or_library/p_hub/gamspy_model.py              # phub3-10-3, fits the demo license
uv run python or_library/p_hub/gamspy_model.py phub2-20-3   # needs a full license
```

[instances.csv](instances.csv) lists two files. Both have the same network with 200 nodes, from Australia Post. `phub2` comes with results for multiple allocation, and `phub3` with results for single allocation.

The published results are for smaller problems with 10, 20, 25, 40 or 50 nodes and 2 to 5 hubs. Each of them combines nodes that are close to each other. `phub3-10-3` has 10 nodes and 3 hubs. The files contain a C program that makes these problems, and [data_loader.py](data_loader.py) does the same in Python. The tests compare it with an example in the file.

OR-Library has two more files. `phub1` is for a related problem with capacities and fixed costs instead of a given number of hubs, and `phub4` has another network with 25 nodes. They aren't used here.

## Results

CPLEX, GAMSPy's default solver for these models, solved every problem below to proven optimality. The sizes are those of the model that GAMSPy generates. It leaves out variables that have no effect, such as the flow from a hub to itself.

### Single allocation

| Problem | Nodes | Hubs | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `phub3-10-2` | 10 | 2 | 1,000 | 201 | 167,493.06 | 167,493.06 [1] | Published |
| `phub3-10-3` | 10 | 3 | 1,000 | 201 | 136,008.13 | 136,008.13 [1] | Published |
| `phub3-10-5` | 10 | 5 | 1,000 | 201 | 91,105.37 | 91,105.37 [1] | Published |
| `phub3-20-3` | 20 | 3 | 8,000 | 801 | 151,533.08 | 151,533.08 [1] | Published |
| `phub3-25-5` | 25 | 5 | 15,625 | 1,251 | 123,574.29 | 123,574.29 [1] | Published |
| `phub3-50-5` | 50 | 5 | 125,000 | 5,001 | 132,366.95 | 132,366.95 [1] | Published |

### Multiple allocation

| Problem | Nodes | Hubs | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `phub2-10-2` | 10 | 2 | 2,010 | 1,311 | 163,603.94 | 163,603.94 [2] | Published |
| `phub2-20-3` | 20 | 3 | 16,020 | 9,221 | 148,048.30 | 148,048.30 [2] | Published |
| `phub2-25-5` | 25 | 5 | 31,275 | 17,526 | 120,581.99 | 120,581.99 [2] | Published |
| `phub2-50-5` | 50 | 5 | 250,050 | 132,551 | 129,412.60 | 129,412.60 [2] | Published |

## Source

- **Instances:** [OR-Library, hub location](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/phubinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by A. T. Ernst and M. Krishnamoorthy.
- **Origin and formulation, single allocation:** A. T. Ernst and M. Krishnamoorthy, ["Efficient algorithms for the uncapacitated single allocation p-hub median problem"](https://doi.org/10.1016/S0966-8349(96)00011-3), *Location Science* 4(3) (1996), 139–154.
- **Origin and formulation, multiple allocation:** A. T. Ernst and M. Krishnamoorthy, ["Exact and heuristic algorithms for the uncapacitated multiple allocation p-hub median problem"](https://doi.org/10.1016/S0377-2217(96)00340-2), *European Journal of Operational Research* 104(1) (1998), 100–112. The paper adds up the last constraint over all origins $`i`$. This model has one for each origin, which gives a stronger linear relaxation.

References:

1. OR-Library, [`phub3`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/phub3.txt), at the end of the file.
2. OR-Library, [`phub2`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/phub2.txt), after the example.
