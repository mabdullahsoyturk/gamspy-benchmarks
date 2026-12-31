# Generalized assignment

Give each job to one agent. An agent can do several jobs, but has a limited capacity, and each job takes up part of it. Both the value of an assignment and the capacity it takes depend on the agent. Find the assignment with the highest total profit, or the lowest total cost.

## Formulation

**Sets**

- $`i \in I`$: agents
- $`j \in J`$: jobs

**Parameters**

- $`v_{ij}`$: profit or cost of giving job $`j`$ to agent $`i`$ (`value` in the code)
- $`u_{ij}`$: capacity that agent $`i`$ needs for job $`j`$ (`usage` in the code)
- $`c_i`$: capacity of agent $`i`$

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if job $`j`$ is given to agent $`i`$ (`assign` in the code)

**Model**

```math
\begin{aligned}
\max \text{ or } \min \quad & \sum_{i \in I} \sum_{j \in J} v_{ij} x_{ij} \\
\text{s.t.} \quad & \sum_{i \in I} x_{ij} = 1 && \forall j \in J \\
& \sum_{j \in J} u_{ij} x_{ij} \le c_i && \forall i \in I \\
& x_{ij} \in \{0, 1\} && \forall i \in I,\ j \in J
\end{aligned}
```

The files `gap1` to `gap12` contain profits to maximize, and `gapa` to `gapd` contain costs to minimize.

## Run it

```bash
uv run python or_library/generalized_assignment/gamspy_model.py           # gap1-1
uv run python or_library/generalized_assignment/gamspy_model.py gap12-1
```

Both fit the demo license. Problems 4 to 6 in each of `gapa` to `gapd` have 2,000 variables or more and need a full license.

Each file contains several problems: `gap12-1` is the first problem in the file `gap12`. [instances.csv](instances.csv) lists the 16 files, with 84 problems in total. In the literature, the problems in `gap1` to `gap12` have names such as `c1060-1`, for the first problem with 10 agents and 60 jobs.

The problems in `gapd` are the hardest. CPLEX solves all others within seconds, but most of these take much longer.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality.

| Problem | Agents | Jobs | Variables | Constraints | Total value | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `gap1-1` | 5 | 15 | 75 | 20 | 336 | 336 [1] | Published |
| `gap1-2` | 5 | 15 | 75 | 20 | 327 | 327 [1] | Published |
| `gap1-3` | 5 | 15 | 75 | 20 | 339 | 339 [1] | Published |
| `gap1-4` | 5 | 15 | 75 | 20 | 341 | 341 [1] | Published |
| `gap1-5` | 5 | 15 | 75 | 20 | 326 | 326 [1] | Published |
| `gap12-1` | 10 | 60 | 600 | 70 | 1,451 | 1,451 [1] | Published |
| `gapc-1` | 5 | 100 | 500 | 105 | 1,931 | 1,931 | Proven |

OR-Library doesn't list optimal values for `gapa` to `gapd`. The value for `gapc-1` comes from our own solve.

## Source

- **Instances:** [OR-Library, generalised assignment problem](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/gapinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin of `gap1` to `gap12`:** I. H. Osman, ["Heuristics for the Generalised Assignment Problem: Simulated Annealing and Tabu Search Approaches"](https://doi.org/10.1007/BF01720977), *OR Spektrum* 17 (1995), 211–225, and D. G. Cattrysse, M. Salomon and L. N. Van Wassenhove, ["A Set Partitioning Heuristic for the Generalized Assignment Problem"](https://doi.org/10.1016/0377-2217(94)90338-7), *European Journal of Operational Research* 72 (1994), 167–174.
- **Origin of `gapa` to `gapd`:** P. C. Chu and J. E. Beasley, ["A Genetic Algorithm for the Generalised Assignment Problem"](https://doi.org/10.1016/S0305-0548(96)00032-9), *Computers & Operations Research* 24 (1997), 17–23.

References:

1. OR-Library, [generalised assignment problem](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/gapinfo.html), table of optimal values.
