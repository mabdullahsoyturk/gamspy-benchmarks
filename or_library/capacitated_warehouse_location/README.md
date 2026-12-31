# Capacitated warehouse location

Choose which warehouses to use, and how much each of them supplies to each customer. Using a warehouse has a fixed cost, and supplying customers from it costs money too. A warehouse can't supply more than its capacity. Minimize the total cost.

## Formulation

**Sets**

- $`i \in I`$: possible warehouses
- $`j \in J`$: customers

**Parameters**

- $`f_i`$: fixed cost of using warehouse $`i`$ (`fixed_cost` in the code)
- $`q_i`$: capacity of warehouse $`i`$ (`capacity` in the code)
- $`d_j`$: demand of customer $`j`$ (`demand` in the code)
- $`c_{ji}`$: cost of supplying all demand of customer $`j`$ from warehouse $`i`$ (`cost` in the code)

**Variables**

- $`u_i \in \{0, 1\}`$: 1 if warehouse $`i`$ is used (`use` in the code)
- $`s_{ji} \ge 0`$: share of the demand of customer $`j`$ that comes from warehouse $`i`$ (`supply` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} f_i u_i + \sum_{j \in J} \sum_{i \in I} c_{ji} s_{ji} \\
\text{s.t.} \quad & \sum_{i \in I} s_{ji} = 1 && \forall j \in J \\
& \sum_{j \in J} d_j s_{ji} \le q_i u_i && \forall i \in I \\
& s_{ji} \le u_i && \forall j \in J,\ i \in I \\
& u_i \in \{0, 1\},\ s_{ji} \ge 0 && \forall j \in J,\ i \in I
\end{aligned}
```

A customer can be supplied from several warehouses. The last constraint isn't needed for a correct solution, because the capacity constraint already keeps unused warehouses from supplying anything. But it makes the bound from the linear relaxation much stronger, which helps the solver.

## Run it

```bash
uv run python or_library/capacitated_warehouse_location/gamspy_model.py              # cap41, fits the demo license
uv run python or_library/capacitated_warehouse_location/gamspy_model.py capa-14000   # needs a full license
```

[instances.csv](instances.csv) lists 40 files. The files `capa`, `capb` and `capc` don't contain the capacity of the warehouses. Each of them is used with four different capacities, so there are 49 instances: `capa-8000` is `capa` with a capacity of 8,000.

## Results

CPLEX, GAMSPy's default solver for this model, solved the first four instances below to proven optimality.

| Instance | Warehouses | Customers | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `cap41` | 16 | 50 | 816 | 866 | 1,040,444.375 | 1,040,444.375 [1] | Published |
| `cap64` | 16 | 50 | 816 | 866 | 1,045,650.250 | 1,045,650.250 [1] | Published |
| `cap134` | 50 | 50 | 2,550 | 2,600 | 928,941.750 | 928,941.750 [1] | Published |
| `capa-14000` | 100 | 1,000 | 100,100 | 101,100 | 17,160,439.013 | 17,160,439.012 [1] | Published |
| `capa-8000` | 100 | 1,000 | 100,100 | 101,100 | 19,240,822.449 | 19,240,822.449 [1] | Published |

For `capa-8000`, it found a solution with the optimal cost, but couldn't prove within 30 minutes that no cheaper one exists. The remaining gap was 0.87%.

## Source

- **Instances:** [OR-Library, capacitated warehouse location](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** J. E. Beasley, ["An algorithm for solving large capacitated warehouse location problems"](https://doi.org/10.1016/0377-2217(88)90175-0), *European Journal of Operational Research* 33(3) (1988), 314–325.
- **Formulation:** the standard model for this problem.

References:

1. OR-Library, [optimal values](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/capopt.txt). The capacities for `capa`, `capb` and `capc` come from this file too.
