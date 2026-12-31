# Assignment

Assign each of $`n`$ items to one of $`n`$ targets, for example workers to tasks. Every item gets exactly one target and every target exactly one item. The total cost should be as low as possible.

## Formulation

**Sets**

- $`i \in I`$: items
- $`j \in J`$: targets, as many as there are items
- $`A \subseteq I \times J`$: pairs $`(i, j)`$ where item $`i`$ can be assigned to target $`j`$ (`allowed` in the code)

**Parameters**

- $`c_{ij}`$: cost of assigning item $`i`$ to target $`j`$

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if item $`i`$ is assigned to target $`j`$ (`assign` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i,j) \in A} c_{ij} x_{ij} \\
\text{s.t.} \quad & \sum_{j : (i,j) \in A} x_{ij} = 1 && \forall i \in I \\
& \sum_{i : (i,j) \in A} x_{ij} = 1 && \forall j \in J \\
& x_{ij} \in \{0, 1\} && \forall (i,j) \in A
\end{aligned}
```

## Linear programming relaxation

The LP relaxation allows an item to be split between targets, so $`0 \le x_{ij}`$ replaces $`x_{ij} \in \{0, 1\}`$. For this problem, that doesn't lower the cost: whenever a full assignment exists, there is an optimal solution in which nothing is split. The optimal value of the relaxation is therefore the same, and `build_model(data, relax=True)` builds it.

## Run it

```bash
uv run python or_library/assignment/gamspy_model.py               # assign100
uv run python or_library/assignment/gamspy_model.py assignp800
```

Both need a full license. `assign100` is the smallest instance and has 10,000 variables, while the demo license allows 2,000.

[instances.csv](instances.csv) lists all 12 instances. The number in the name is the number of items. In the ones that start with `assignp`, only some assignments are allowed.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality, both the model and its LP relaxation. The two give the same cost.

| Instance | Items | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|
| `assign100` | 100 | 10,000 | 200 | 305 | 305 [1] | Published |
| `assign800` | 800 | 640,000 | 1,600 | 1,552 | 1,552 [1] | Published |
| `assignp800` | 800 | 100,057 | 1,600 | 2,239 | 2,239 [1] | Published |
| `assignp5000` | 5,000 | 99,969 | 10,000 | 48,533 | 48,533 [1] | Published |

## Source

- **Instances:** [OR-Library, assignment problem](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/assigninfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** J. E. Beasley, ["Linear Programming on Cray Supercomputers"](https://doi.org/10.1057/jors.1990.21), *Journal of the Operational Research Society* 41 (1990), 133–139.

References:

1. OR-Library, [optimal values for assignment](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/assignopt.txt).
