# Weighted tardiness

Jobs are done one after the other on one machine. Each job has a due date and a weight. If a job is finished late, it costs its weight for each unit of time after the due date. Find the order of jobs with the lowest total cost.

## Formulation

**Sets**

- $`i, j \in J`$: jobs

**Parameters**

- $`p_j`$: time that job $`j`$ takes (`time` in the code)
- $`w_j`$: cost for each unit of time that job $`j`$ is late (`weight` in the code)
- $`d_j`$: due date of job $`j`$ (`due` in the code)
- $`P = \sum_{j \in J} p_j`$: time that all jobs take together (`total_time` in the code)

**Variables**

- $`b_{ij} \in \{0, 1\}`$, for $`i < j`$: 1 if job $`i`$ is done before job $`j`$, 0 if $`j`$ is done before $`i`$ (`before` in the code)
- $`C_j \ge 0`$: time when job $`j`$ is finished (`end` in the code)
- $`L_j \ge 0`$: how late job $`j`$ is finished (`late` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{j \in J} w_j L_j \\
\text{s.t.} \quad & C_j = p_j + \sum_{i \in J:\ i < j} p_i b_{ij} + \sum_{i \in J:\ i > j} p_i (1 - b_{ji}) && \forall j \in J \\
& C_j \ge C_i + p_j - P (1 - b_{ij}) && \forall i < j \\
& C_i \ge C_j + p_i - P b_{ij} && \forall i < j \\
& L_j \ge C_j - d_j && \forall j \in J \\
& b_{ij} \in \{0, 1\},\ C_j \ge 0,\ L_j \ge 0
\end{aligned}
```

The first constraint says that a job is finished after all jobs before it, and its own time. The next two make sure that the values of $`b`$ belong to a real order, and not to a circle such as 1 before 2, 2 before 3, and 3 before 1. For each pair, only one of them matters. In the other one, $`P`$ makes the right side so small that it has no effect.

**Fixed variables**

Suppose that job $`i`$ is at least as short and as important as job $`j`$, and is due at the same time or earlier: $`p_i \le p_j`$, $`w_i \ge w_j`$ and $`d_i \le d_j`$. There is an optimal order that has $`i`$ before $`j`$ for all such pairs [1]. If two jobs are the same, the one with the lower number goes first. The model fixes $`b_{ij}`$ for these pairs, which makes it much easier to solve.

## Run it

```bash
uv run python or_library/weighted_tardiness/gamspy_model.py           # wt40-28
uv run python or_library/weighted_tardiness/gamspy_model.py wt40-30
```

Both fit the demo license.

[instances.csv](instances.csv) lists three files with 40, 50 and 100 jobs. Each file has 125 problems: `wt40-28` is problem 28 in `wt40`.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem in this table to proven optimality.

| Problem | Jobs | Variables | Constraints | Weighted tardiness | Reference value | Type |
|---|---|---|---|---|---|---|
| `wt40-1` | 40 | 860 | 1,640 | 913 | 913 [2] | Published |
| `wt40-27` | 40 | 860 | 1,640 | 64 | 64 [2] | Published |
| `wt40-28` | 40 | 860 | 1,640 | 15 | 15 [2] | Published |
| `wt40-30` | 40 | 860 | 1,640 | 98 | 98 [2] | Published |
| `wt40-51` | 40 | 860 | 1,640 | 0 | 0 [2] | Published |
| `wt50-26` | 50 | 1,325 | 2,550 | 2 | 2 [3] | Published |

Except for `wt40-1`, these problems have little tardiness in an optimal order. Problems with more tardiness are often much harder for this model.

For `wt50-1`, CPLEX stopped at a 30-minute limit with a weighted tardiness of 2,259 and a lower bound of 0. So it proved nothing about the optimum. The published value is 2,134 [3]. This model also has 1,325 variables and 2,550 constraints.

## Source

- **Instances:** [OR-Library, weighted tardiness](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/wtinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by R. K. Congram and C. N. Potts.
- **Origin:** H. A. J. Crauwels, C. N. Potts and L. N. Van Wassenhove, ["Local Search Heuristics for the Single Machine Total Weighted Tardiness Scheduling Problem"](https://doi.org/10.1287/ijoc.10.3.341), *INFORMS Journal on Computing* 10(3) (1998), 341–350.
- **Formulation:** a standard model that decides the order of each pair of jobs.

References:

1. A. H. G. Rinnooy Kan, B. J. Lageweg and J. K. Lenstra, ["Minimizing Total Costs in One-Machine Scheduling"](https://doi.org/10.1287/opre.23.5.908), *Operations Research* 23(5) (1975), 908–927.
2. [wtopt40.txt](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/wtopt40.txt).
3. [wtopt50.txt](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/wtopt50.txt).
