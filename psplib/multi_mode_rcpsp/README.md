# Multi-mode RCPSP

The resource-constrained project scheduling problem with *modes*: a project consists of jobs, and each job can be done in different ways. For example, it can be done faster with more people. Choose a mode and a start time for each job, so that the project finishes as early as possible.

- **Order:** some jobs have to wait for other jobs to end.
- **Renewable resources**, such as people or machines, are available again in every period. A job uses a fixed amount in every period in which it runs.
- **Nonrenewable resources**, such as money, have a budget for the whole project.

If every job has only one mode, this is the [single-mode RCPSP](../single_mode_rcpsp/README.md). The budgets then don't matter, because there is nothing to choose.

## Formulation

Time is divided into periods, and a binary variable says in which mode and at which time each job starts [1].

**Sets**

- $`i, j \in J`$: jobs, numbered $`1, \dots, e`$. Jobs $`1`$ and $`e`$ take no time. They mark the start and end of the project.
- $`k \in K`$: modes
- $`t, s \in T`$: times $`0, 1, \dots, H`$
- $`r \in R`$: renewable resources
- $`n \in N`$: nonrenewable resources
- $`P`$: pairs $`(i, j)`$ where job $`i`$ must end before job $`j`$ starts
- $`W_j`$: pairs $`(k, t)`$ of a mode and a time at which job $`j`$ can start (`window` in the code)

**Parameters**

- $`d_{jk}`$: number of periods that job $`j`$ takes in mode $`k`$
- $`u_{jkr}`$: amount of resource $`r`$ that job $`j`$ uses in every period in which it runs
- $`c_r`$: amount of resource $`r`$ available in every period
- $`w_{jkn}`$: amount of resource $`n`$ that job $`j`$ uses in total (`spending` in the code)
- $`b_n`$: amount of resource $`n`$ available for the whole project

**Variables**

- $`x_{jkt} \in \{0, 1\}`$: 1 if job $`j`$ starts in mode $`k`$ at time $`t`$ (`start` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(k, t) \in W_e} t\, x_{ekt} \\
\text{s.t.} \quad & \sum_{(k, t) \in W_j} x_{jkt} = 1 && \forall j \in J \\
& \sum_{(k, t) \in W_j} t\, x_{jkt} \ge \sum_{(k, t) \in W_i} (t + d_{ik})\, x_{ikt} && \forall (i, j) \in P \\
& \sum_{j \in J} \sum_{\substack{(k, s) \in W_j \\ t - d_{jk} < s \le t}} u_{jkr} x_{jks} \le c_r && \forall r \in R,\ t \in T \\
& \sum_{j \in J} \sum_{(k, t) \in W_j} w_{jkn} x_{jkt} \le b_n && \forall n \in N
\end{aligned}
```

The third constraint adds up the jobs that are running at time $`t`$, which are the ones that started at most $`d_{jk} - 1`$ periods earlier.

## Keeping the model small

The number of variables grows with the number of times $`H`$. The files suggest a safe value: 77 periods for `j1010_1`. The data loader finds a smaller one:

1. It leaves out modes that need more of a resource than there is, in one period or in total.
2. It chooses a mode for each job, so that the budgets are enough. It starts with the fastest modes, and changes one mode at a time.
3. With these modes, it builds a schedule in the same way as for the single-mode RCPSP. The optimum can't be later than the end of this schedule, so it's used as $`H`$. For `j1010_1`, it's 26.
4. $`W_j`$ leaves out times that are too early for the jobs before $`j`$, or too late for the jobs after it to end by $`H`$.

If step 2 finds nothing, $`H`$ is the value from the file. This happens for less than 1% of the projects that have a schedule.

## Run it

```bash
uv run python psplib/multi_mode_rcpsp/gamspy_model.py          # example
uv run python psplib/multi_mode_rcpsp/gamspy_model.py j1010_1
uv run python psplib/multi_mode_rcpsp/gamspy_model.py j2010_1
```

These fit the demo license. In the sets with 10 to 20 jobs, almost all instances do, but in `j30`, about a third need a full license. [example](data/example.mm) is a small instance that we made up.

A name of PSPLIB consists of the set, the group and the number within the group: `j1010_1` is the first instance of group 10 in the set `j10`. In the sets `j10` to `j30`, the number is the number of jobs. The set `n0` has 10 to 20 jobs and no budgets. In the other sets, there are 16 jobs, and something else is different: the number of modes in `m1` to `m5`, for example. PSPLIB offers 20 sets with 11,182 instances in total, which are listed in [instances.csv](instances.csv) and downloaded when they are first used.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality. The number of jobs doesn't count the two that mark the start and end.

| Instance | Jobs | First schedule | Variables | Constraints | Project length | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `example` | 6 | 12 | 109 | 45 | 9 | 9 | Proven |
| `j1010_1` | 10 | 26 | 345 | 84 | 17 | 17 [2] | Published |
| `j1037_3` | 10 | 51 | 1,182 | 134 | 29 | 29 [2] | Published |
| `m510_1` | 16 | 19 | 477 | 91 | 15 | 15 [2] | Published |
| `j2010_1` | 20 | 23 | 481 | 110 | 18 | 18 [2] | Published |
| `j205_7` | 20 | 49 | 1,804 | 162 | 42 | 42 [2] | Published |
| `j3010_1` | 30 | 26 | 419 | 143 | 26 | 26 [3] | Published |
| `j3029_1` | 30 | 54 | 2,122 | 200 | 46 | 46 [3] | Published |

For `example`, the tests get the same length with a separate method that tries all modes and all orders of the jobs. `j3029_1` is the larger instance that we gave a time limit of 30 minutes. For the 30-job instances, PSPLIB only has the best known values, and lists none of them as proven optimal. Our solves prove it for the two in the table.

**Projects without a schedule:** in the set `j30`, 88 of the 640 projects aren't in PSPLIB's list of solutions. For one of them, `j301_1`, the tests check that the model has no solution. For the other sets, PSPLIB's lists name such projects, but there are no files for them.

## Source

- **Instances:** [PSPLIB](https://www.om-db.wi.tum.de/psplib/getdata.php?mode=mm), R. Kolisch and A. Sprecher, ["PSPLIB - A project scheduling problem library"](https://doi.org/10.1016/S0377-2217(96)00170-1), *European Journal of Operational Research* 96 (1997), 205–216.
- **License:** we found no license on the PSPLIB site.

References:

1. F. B. Talbot, ["Resource-Constrained Project Scheduling with Time-Resource Tradeoffs: The Nonpreemptive Case"](https://doi.org/10.1287/mnsc.28.10.1197), *Management Science* 28(10) (1982), 1197–1210.
2. PSPLIB, optimal solutions for the sets [j10](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=j10&mode=mm&type=opt), [j20](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=j20&mode=mm&type=opt) and [m5](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=m5&mode=mm&type=opt), by A. Sprecher and A. Drexl.
3. PSPLIB, [best known solutions for 30 jobs](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=j30&mode=mm&type=hrs).
