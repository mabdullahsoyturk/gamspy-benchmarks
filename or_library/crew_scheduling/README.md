# Crew scheduling

A number of tasks have fixed start and finish times. A fixed number of crews does them all, one after another. Only some tasks can follow each other, and each such transition has a cost. A crew can't be on duty longer than the time limit, counted from the start of its first task to the finish of its last. Find the cheapest schedule.

## Formulation

**Sets**

- $`i, j \in I`$: tasks
- $`A`$: pairs $`(i, j)`$ where task $`j`$ can come directly after task $`i`$ (`can_follow` in the code)

**Parameters**

- $`s_i`$: start time of task $`i`$ (`start` in the code)
- $`f_i`$: finish time of task $`i`$ (`finish` in the code)
- $`c_{ij}`$: cost of doing task $`j`$ directly after task $`i`$ (`cost` in the code)
- $`T`$: time limit of a crew (`limit` in the code)
- $`K`$: number of crews (`crews` in the code)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if a crew does task $`j`$ directly after task $`i`$ (`follow` in the code)
- $`y_i \in \{0, 1\}`$: 1 if task $`i`$ is the first task of a crew (`first` in the code)
- $`d_i`$: how long the crew has been on duty when it finishes task $`i`$ (`on_duty` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i,j) \in A} c_{ij} x_{ij} \\
\text{s.t.} \quad & y_j + \sum_{i : (i,j) \in A} x_{ij} = 1 && \forall j \in I \\
& \sum_{j : (i,j) \in A} x_{ij} \le 1 && \forall i \in I \\
& \sum_{i \in I} y_i = K \\
& d_j \ge d_i + f_j - f_i - (T + s_j - f_i)(1 - x_{ij}) && \forall (i,j) \in A \\
& f_i - s_i \le d_i \le T && \forall i \in I \\
& x_{ij} \in \{0, 1\} && \forall (i,j) \in A \\
& y_i \in \{0, 1\} && \forall i \in I
\end{aligned}
```

The first two constraints connect the tasks into one chain per crew, and the third fixes the number of chains. A chain can't run in a circle, because in all instances a task only starts after the task before it has finished. The fourth keeps track of the time on duty: if task $`j`$ follows task $`i`$, the time grows by $`f_j - f_i`$. If it doesn't, the last term makes the constraint hold for all allowed values of $`d_i`$ and $`d_j`$. The fifth contains the time limit.

## Run it

```bash
uv run python or_library/crew_scheduling/gamspy_model.py              # csp50 with 27 crews
uv run python or_library/crew_scheduling/gamspy_model.py csp100 44    # 44 crews
```

Both fit the demo license.

[instances.csv](instances.csv) lists all ten instances. The number in the name is the number of tasks. The files don't contain the number of crews, so it is the second argument. With fewer crews, it is harder to find a schedule. For `csp50`, 27 is the lowest possible number.

## Results

CPLEX, GAMSPy's default solver for this model, solved every case below to proven optimality. It also proved that `csp50` has no solution with 26 crews.

| Instance | Tasks | Crews | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `csp50` | 50 | 27 | 273 | 266 | 3,139 | 3,139 [1] | Published |
| `csp50` | 50 | 28 | 273 | 266 | 2,706 | 2,706 | Proven |
| `csp50` | 50 | 30 | 273 | 266 | 2,092 | 2,092 | Proven |
| `csp100` | 100 | 44 | 915 | 903 | 4,812 | 4,812 | Proven |
| `csp150` | 150 | 75 | 1,655 | 1,637 | 4,981 | 4,981 | Proven |

The number of constraints doesn't include the second constraint for tasks that no task can follow, because GAMSPy leaves out empty ones.

The optimal values are in the paper that introduced the instances, but OR-Library doesn't list them, and we couldn't access the paper.

## Source

- **Instances:** [OR-Library, crew scheduling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/cspinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** J. E. Beasley and B. Cao, ["A Tree Search Algorithm for the Crew Scheduling Problem"](https://doi.org/10.1016/0377-2217(95)00093-3), *European Journal of Operational Research* 94 (1996), 517–526.

References:

1. opt100, [crew scheduling problem](https://scmopt.github.io/opt100/80csp.html) (in Japanese). The page solves `csp50` with 27 crews to optimality.
