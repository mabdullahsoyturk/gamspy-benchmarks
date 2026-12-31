# Multi-demand multidimensional knapsack

Choose items to get the highest total profit. Each item takes an amount of several limited resources, and the chosen items must fit within all of them. Each item also adds an amount to one or more targets, and the chosen items must reach all of them. Some items can have a negative profit, but may still be needed to reach a target.

Without targets, this is the multidimensional knapsack problem.

## Formulation

**Sets**

- $`i \in I`$: limited resources
- $`j \in J`$: items
- $`d \in D`$: targets to reach

**Parameters**

- $`p_j`$: profit of item $`j`$ (`profit` in the code)
- $`b_i`$: available amount of resource $`i`$ (`capacity` in the code)
- $`r_{ij}`$: amount of resource $`i`$ that item $`j`$ takes (`usage` in the code)
- $`t_d`$: amount that target $`d`$ needs (`demand` in the code)
- $`a_{dj}`$: amount that item $`j`$ adds to target $`d`$ (`contribution` in the code)

**Variables**

- $`x_j \in \{0, 1\}`$: 1 if item $`j`$ is chosen (`choose` in the code)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{j \in J} p_j x_j \\
\text{s.t.} \quad & \sum_{j \in J} r_{ij} x_j \le b_i && \forall i \in I \\
& \sum_{j \in J} a_{dj} x_j \ge t_d && \forall d \in D \\
& x_j \in \{0, 1\} && \forall j \in J
\end{aligned}
```

## Run it

```bash
uv run python or_library/multi_demand_multidimensional_knapsack/gamspy_model.py                # mdmkp_ct1-3
uv run python or_library/multi_demand_multidimensional_knapsack/gamspy_model.py mdmkp_ct1-9
```

Both fit the demo license, and so do all other problems here.

[instances.csv](instances.csv) lists the nine files. They have 90 problems each, so 810 in total:

| Files | Items | Resources |
|---|---|---|
| `mdmkp_ct1`, `mdmkp_ct2`, `mdmkp_ct3` | 100, 250, 500 | 5 |
| `mdmkp_ct4`, `mdmkp_ct5`, `mdmkp_ct6` | 100, 250, 500 | 10 |
| `mdmkp_ct7`, `mdmkp_ct8`, `mdmkp_ct9` | 100, 250, 500 | 30 |

Six problems in a row have the same items, resources and targets. The first three have only positive profits, and the next three also have negative ones. Within each three, the first has one target, the second has half as many targets as resources (rounded down), and the third has as many targets as resources. So `mdmkp_ct1-1` to `mdmkp_ct1-6` belong together, and `mdmkp_ct1-7` starts the next six.

The problems in `mdmkp_ct1` are the smallest ones. Many of the larger problems take a long time to solve to proven optimality.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality.

| Problem | Items | Resources | Targets | Variables | Constraints | Total profit | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `mdmkp_ct1-2` | 100 | 5 | 2 | 100 | 7 | 28,384 | 28,384 | Proven |
| `mdmkp_ct1-3` | 100 | 5 | 5 | 100 | 10 | 21,892 | 21,892 | Proven |
| `mdmkp_ct1-9` | 100 | 5 | 5 | 100 | 10 | 26,280 | 26,280 | Proven |
| `mdmkp_ct1-12` | 100 | 5 | 5 | 100 | 10 | 10,625 | 10,625 | Proven |

OR-Library doesn't list optimal values for these problems, so they come from our own solves.

## Source

- **Instances:** [OR-Library, multi-demand multidimensional knapsack problem](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/mdmkpinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by P. Cappanera and M. Trubian.
- **Origin:** P. Cappanera and M. Trubian, ["A Local-Search-Based Heuristic for the Demand-Constrained Multidimensional Knapsack Problem"](https://doi.org/10.1287/ijoc.1030.0050), *INFORMS Journal on Computing* 17 (2005), 82–98.
