# Shift minimization personnel task

Tasks have to be done at fixed times. Each worker can only do some of them, and only one task at a time. Assign all tasks, so that as few workers as possible are needed.

## Formulation

**Sets**

- $`w \in W`$: workers
- $`t \in T`$: tasks
- $`T_w \subseteq T`$: tasks that worker $`w`$ can do (`can_do` in the code)
- $`g \in G`$: groups of tasks that are all running at the same moment
- $`T_g \subseteq T`$: tasks in group $`g`$ (`in_group` in the code)

**Variables**

- $`x_{wt} \in \{0, 1\}`$: 1 if worker $`w`$ does task $`t`$ (`assign` in the code)
- $`u_w \in \{0, 1\}`$: 1 if worker $`w`$ does any task (`use` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{w \in W} u_w \\
\text{s.t.} \quad & \sum_{w \in W:\ t \in T_w} x_{wt} = 1 && \forall t \in T \\
& \sum_{t \in T_g \cap T_w} x_{wt} \le u_w && \forall w \in W,\ g \in G \\
& x_{wt}, u_w \in \{0, 1\}
\end{aligned}
```

The first constraint assigns each task to one worker. The second one says that a worker does at most one task of each group, and none if the worker isn't used.

The number of running tasks only grows when a task starts. So it is enough to look at the moments when a task starts. If all tasks of a group are also in another group, the smaller group isn't needed. A worker can start a task at the moment when another one ends.

## Run it

```bash
uv run python or_library/shift_minimization/gamspy_model.py                     # data_1_23_40_66, fits the demo license
uv run python or_library/shift_minimization/gamspy_model.py data_6_48_80_66     # needs a full license
```

[instances.csv](instances.csv) lists the only file, `ptask`. It is an archive of 137 instances with 22 to 422 workers and 40 to 2,105 tasks. The first three numbers in a name are the number of the instance, the number of workers and the number of tasks. The last one says roughly how many of the tasks a worker can do on average, in percent. Four small instances are in the [data](data) folder. The others are downloaded when they are needed.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance in this table to proven optimality.

| Instance | Workers | Tasks | Variables | Constraints | Workers needed | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `data_1_23_40_66` | 23 | 40 | 677 | 293 | 20 | 20 [1] | Published |
| `data_5_25_60_33` | 25 | 60 | 568 | 560 | 20 | 20 [1] | Published |
| `data_6_48_80_66` | 48 | 80 | 2,651 | 944 | 40 | 40 [1] | Published |
| `data_13_25_120_33` | 25 | 120 | 1,098 | 1,445 | 20 | 20 [1] | Published |
| `data_21_93_175_33` | 93 | 175 | 5,606 | 4,360 | 80 | 80 [1] | Published |
| `data_50_187_447_66` | 187 | 447 | 55,439 | 26,253 | 160 | 160 [1] | Published |

Larger instances are harder. For `data_100_194_956_66`, with 194 workers and 956 tasks, CPLEX stopped at a 30-minute limit with 165 workers. Its lower bound was 0, so it proved nothing about the optimum. The best published solution needs 160 workers [1]. That is optimal, because 160 tasks run at the same moment. This model has 123,578 variables and 68,856 constraints.

## Source

- **Instances:** [OR-Library, shift minimization personnel task scheduling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/ptaskinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by D. Baatar.
- **Origin and formulation:** M. Krishnamoorthy, A. T. Ernst and D. Baatar, ["Algorithms for large scale Shift Minimisation Personnel Task Scheduling Problems"](https://doi.org/10.1016/j.ejor.2011.11.034), *European Journal of Operational Research* 219(1) (2012), 34–48.

References:

1. P. Smet, T. Wauters, M. Mihaylov and G. Vanden Berghe, [detailed results](https://people.cs.kuleuven.be/~pieter.smet/smptsp.html) for ["The shift minimisation personnel task scheduling problem: A new hybrid approach and computational insights"](https://doi.org/10.1016/j.omega.2014.02.003), *Omega* 46 (2014), 64–73. Their best solution for each instance needs as many workers as the lower bound, so it is optimal.
