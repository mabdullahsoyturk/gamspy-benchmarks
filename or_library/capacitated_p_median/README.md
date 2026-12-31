# Capacitated p-median

Choose $`p`$ customers as medians, and assign every customer to one median. The customers of a median can't need more than its capacity. Minimize the total distance between the customers and their medians. This is also known as capacitated clustering: each median is the center of a cluster of customers.

## Formulation

**Sets**

- $`i, j \in I`$: customers

**Parameters**

- $`q_i`$: demand of customer $`i`$ (`demand` in the code)
- $`d_{ij}`$: distance between the customers $`i`$ and $`j`$ (`distance` in the code)
- $`Q`$: capacity of each median (`data.capacity` in the code)
- $`p`$: number of medians (`data.p` in the code)

**Variables**

- $`y_j \in \{0, 1\}`$: 1 if customer $`j`$ is a median (`median` in the code)
- $`x_{ij} \in \{0, 1\}`$: 1 if customer $`i`$ is assigned to median $`j`$ (`assign` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} \sum_{j \in I} d_{ij} x_{ij} \\
\text{s.t.} \quad & \sum_{j \in I} x_{ij} = 1 && \forall i \in I \\
& \sum_{i \in I} q_i x_{ij} \le Q y_j && \forall j \in I \\
& \sum_{j \in I} y_j = p \\
& x_{ij} \le y_j && \forall i, j \in I \\
& x_{ij}, y_j \in \{0, 1\} && \forall i, j \in I
\end{aligned}
```

The last constraint isn't needed for a correct solution, because the capacity constraint already keeps customers away from customers that aren't medians. But it makes the bound from the linear relaxation stronger, which helps the solver.

The distances are straight lines between the coordinates in the file, rounded down to whole numbers. The published results use the same distances.

## Run it

```bash
uv run python or_library/capacitated_p_median/gamspy_model.py              # pmedcap1-1
uv run python or_library/capacitated_p_median/gamspy_model.py pmedcap1-11
```

Both need a full license.

[instances.csv](instances.csv) lists the only file, `pmedcap1`. It contains 20 problems: `pmedcap1-11` is problem 11. The first ten have 50 customers and 5 medians, the others 100 customers and 10 medians.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality.

| Problem | Customers | Medians | Variables | Constraints | Total distance | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `pmedcap1-1` | 50 | 5 | 2,550 | 2,601 | 713 | 713 [1] | Published |
| `pmedcap1-5` | 50 | 5 | 2,550 | 2,601 | 664 | 664 [1] | Published |
| `pmedcap1-11` | 100 | 10 | 10,100 | 10,201 | 1,006 | 1,006 [1] | Published |
| `pmedcap1-20` | 100 | 10 | 10,100 | 10,201 | 1,005 | 1,005 [1] | Published |

## Source

- **Instances:** [OR-Library, capacitated p-median](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/pmedcapinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by I. H. Osman.
- **Origin:** I. H. Osman and N. Christofides, ["Capacitated clustering problems by hybrid simulated annealing and tabu search"](https://doi.org/10.1016/0969-6016(94)90032-9), *International Transactions in Operational Research* 1(3) (1994), 317–336.
- **Formulation:** the standard model for this problem.

References:

1. Osman and Christofides, as above. The [data file](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/pmedcap1.txt) contains the best values from the paper.
