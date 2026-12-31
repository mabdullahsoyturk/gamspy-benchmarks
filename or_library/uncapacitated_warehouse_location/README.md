# Uncapacitated warehouse location

Choose which warehouses to use, and which of them supply each customer. Using a warehouse has a fixed cost, and supplying customers from it costs money too. A warehouse can supply any number of customers. Minimize the total cost.

## Formulation

**Sets**

- $`i \in I`$: possible warehouses
- $`j \in J`$: customers

**Parameters**

- $`f_i`$: fixed cost of using warehouse $`i`$ (`fixed_cost` in the code)
- $`c_{ji}`$: cost of supplying all demand of customer $`j`$ from warehouse $`i`$ (`cost` in the code)

**Variables**

- $`u_i \in \{0, 1\}`$: 1 if warehouse $`i`$ is used (`use` in the code)
- $`s_{ji} \ge 0`$: share of the demand of customer $`j`$ that comes from warehouse $`i`$ (`supply` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} f_i u_i + \sum_{j \in J} \sum_{i \in I} c_{ji} s_{ji} \\
\text{s.t.} \quad & \sum_{i \in I} s_{ji} = 1 && \forall j \in J \\
& s_{ji} \le u_i && \forall j \in J,\ i \in I \\
& u_i \in \{0, 1\},\ s_{ji} \ge 0 && \forall j \in J,\ i \in I
\end{aligned}
```

The shares don't need to be binary. Once the warehouses are chosen, it is always optimal to supply each customer from the cheapest one only.

The second constraint could be written once per warehouse, as $`\sum_{j} s_{ji} \le |J| u_i`$. That gives a smaller model, but a much weaker bound from the linear relaxation.

## Run it

```bash
uv run python or_library/uncapacitated_warehouse_location/gamspy_model.py        # cap71, fits the demo license
uv run python or_library/uncapacitated_warehouse_location/gamspy_model.py capa   # needs a full license
```

[instances.csv](instances.csv) lists all 15 instances. The files were made for [capacitated warehouse location](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html). So they also have demands and a place for capacities, which don't matter here.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality.

| Instance | Warehouses | Customers | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `cap71` | 16 | 50 | 816 | 850 | 932,615.750 | 932,615.750 [1] | Published |
| `cap134` | 50 | 50 | 2,550 | 2,550 | 928,941.750 | 928,941.750 [1] | Published |
| `capa` | 100 | 1,000 | 100,100 | 101,000 | 17,156,454.478 | 17,156,454.478 [1] | Published |
| `capc` | 100 | 1,000 | 100,100 | 101,000 | 11,505,594.329 | 11,505,594.329 [1] | Published |

## Source

- **Instances:** [OR-Library, uncapacitated warehouse location](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/uncapinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** J. E. Beasley, ["Lagrangean heuristics for location problems"](https://doi.org/10.1016/0377-2217(93)90118-7), *European Journal of Operational Research* 65(3) (1993), 383–399.
- **Formulation:** the standard model for this problem.

References:

1. OR-Library, [optimal values](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/uncapopt.txt).
