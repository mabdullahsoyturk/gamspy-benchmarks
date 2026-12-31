# Concave-cost network flow

Goods must be brought from one source to all customers of a network. A customer can also pass on goods to others. The cost of a connection depends on the flow in a concave way: an extra unit never costs more than the one before. Find the flows with the lowest total cost.

- **One source:** the source has enough goods for all customers, and each connection can carry any amount.
- **Concave costs:** it is good to put a lot of flow on few connections. If goods can't flow in circles, there is always a cheapest solution in which each customer gets all of its goods from one node. So the connections that are used form a tree.
- **Cost functions:** a flow of $`x > 0`$ on a connection costs $`-a x^2 + b x + c`$, and no flow costs nothing. OR-Library uses the same data with three functions:

| Function | Cost | Meaning |
|---|---|---|
| 1 | $`-a x^2 + b x + c`$ | fixed cost, and each unit is cheaper than the one before |
| 2 | $`-a x^2 + b x`$ | no fixed cost |
| 3 | $`b x + c`$ | fixed cost, and each unit costs the same |

## Formulation

All demands are whole numbers. So in a tree, each flow is a whole number too, and there are only a few possible flows for each connection. The model chooses one of them. This way, the cost of each choice can be calculated in advance, and the model is linear although the costs aren't.

**Sets**

- $`i, j \in N`$: nodes, and $`C \subset N`$: customers, which are all nodes but the source (`customer` in the code)
- $`A`$: connections from $`i`$ to $`j`$ (`arc` in the code)
- $`l \in \{1, \dots, D\}`$: possible flows (`level` in the code), where $`D`$ is the total demand
- $`L`$: choices $`(i, j, l)`$ with $`(i, j) \in A`$ and $`q_j \le l \le D - q_i`$ (`choice` in the code). A smaller flow isn't enough for $`j`$. With a larger flow, nothing would be left for $`i`$.

**Parameters**

- $`q_i`$: demand of customer $`i`$, and 0 for the source (`demand` in the code)
- $`a_{ij}, b_{ij}, c_{ij}`$: numbers in the cost function (`a`, `b` and `c` in the code)
- $`k_{ijl} = -a_{ij} l^2 + b_{ij} l + c_{ij}`$: cost of the flow $`l`$ from $`i`$ to $`j`$ (`cost` in the code)

**Variables**

- $`x_{ijl} \in \{0, 1\}`$: 1 if exactly the flow $`l`$ goes from $`i`$ to $`j`$ (`send` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j,l) \in L} k_{ijl} x_{ijl} \\
\text{s.t.}\quad & \sum_{i, l : (i,j,l) \in L} x_{ijl} = 1 && j \in C \\
& \sum_{i, l : (i,j,l) \in L} l\, x_{ijl} - \sum_{i, l : (j,i,l) \in L} l\, x_{jil} = q_j && j \in C
\end{aligned}
```

- **One supplier:** each customer gets its goods from exactly one node, with one flow.
- **Demand:** each customer keeps its demand and passes on the rest. So the flow gets smaller at each customer, and circles aren't possible.

## Run it

```bash
uv run python or_library/concave_cost_network_flow/gamspy_model.py                  # CCNFP10g1a-1
uv run python or_library/concave_cost_network_flow/gamspy_model.py CCNFP10g1a-3     # the same network with function 3
uv run python or_library/concave_cost_network_flow/gamspy_model.py CCNFP25g5a-1     # a network with 25 nodes
```

The last number in a name is the cost function, and the first is the number of nodes. `CCNFP10g1a` fits the demo license, but `CCNFP25g5a` doesn't.

## Data

There are 240 files with 10 to 50 nodes, all in one [archive](instances.csv). We use the numbers exactly as OR-Library describes them, but two things are unusual:

- **Negative costs:** with functions 1 and 2, most connections in most files have a negative cost for large flows, because $`a`$ is large. So the total cost can be negative too. If goods could flow in circles, the cost would even have no lower limit. That is why the model needs the rule that each customer has only one supplier.
- **A number that doesn't fit:** the file `CCNFP30g4a` also has an upper bound of 22,768, without an explanation. The lowest cost with function 3 is 23,232, and functions 1 and 2 give negative costs. So the authors may have used a smaller $`a`$, but we found no source for that.

## Results

We found no published values for single problems, only average results. CPLEX, GAMSPy's default solver for this model, solved all problems in this table to proven optimality.

| Problem | Nodes | Connections | Total demand | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `CCNFP10g1a-1` | 10 | 33 | 24 | 658 | 18 | 109,945 | 109,945 | Proven |
| `CCNFP10g1a-2` | 10 | 33 | 24 | 658 | 18 | -24,053 | -24,053 | Proven |
| `CCNFP10g1a-3` | 10 | 33 | 24 | 658 | 18 | 120,950 | 120,950 | Proven |
| `CCNFP15g5b-1` | 15 | 43 | 40 | 1,530 | 28 | -107,963 | -107,963 | Proven |
| `CCNFP25g5a-1` | 25 | 65 | 61 | 3,706 | 48 | -398,613 | -398,613 | Proven |
| `CCNFP25g1a-3` | 25 | 77 | 65 | 4,707 | 48 | 359,743 | 359,743 | Proven |
| `CCNFP30g5a-1` | 30 | 78 | 78 | 5,763 | 58 | -672,625 | -672,625 | Proven |

For `CCNFP10g1a`, we also got the same costs with a quadratic model, and the tests compare small random problems with a method that tries all trees.

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/netflowccinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** D. B. M. M. Fontes, E. Hadjiconstantinou and N. Christofides, ["Upper bounds for single-source uncapacitated concave minimum-cost network flow problems"](https://doi.org/10.1002/net.10076), *Networks* 41(4) (2003), 221–228.
- **Formulation:** our own.
