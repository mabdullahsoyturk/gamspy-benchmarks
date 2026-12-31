# Cumulative scheduling

Several jobs can run on one machine at the same time, but they share its capacity. Each job has a duration, a release time, a due time and a part of the capacity that it uses. Choose the start times so that the running jobs never use more than the capacity.

T. Yunes made ten instances with 50 jobs, and submitted some of them to MIPLIB [1, 2]. This folder has two versions of the problem: end the last job as early as possible (makespan), or make the weighted delay of the starts as small as possible. In these files, all weights are 1.

## Formulation

**Sets**

- $`J`$: jobs
- $`T`$: times
- $`S_j \subseteq T`$: possible start times of job $`j`$ (`can_start` in the code). Then it doesn't start before its release time, and it ends by its due time.

**Parameters**

- $`p_j`$: duration (`duration`)
- $`r_j`$: release time (`release`)
- $`c_j`$: capacity that the job uses (`use`)
- $`w_j`$: cost of each time step of delay (`weight`)
- $`C`$: capacity

**Variables**

- $`x_{jt} \in \{0, 1\}`$ for $`t \in S_j`$: 1 if the job starts at this time (`start`)
- $`z \ge 0`$: end of the last job (`makespan`)

**Model for the delay**

```math
\begin{aligned}
\min \quad & \sum_{j \in J} \sum_{t \in S_j} w_j (t - r_j) \, x_{jt} \\
\text{s.t.} \quad & \sum_{t \in S_j} x_{jt} = 1 && \forall j \\
& \sum_{j \in J} \ \sum_{s \in S_j : t - p_j < s \le t} c_j \, x_{js} \le C && \forall t
\end{aligned}
```

The constraints say that each job starts once, and that the jobs that run at time $`t`$ don't use more than the capacity.

**Model for the makespan**

The objective is $`\min z`$, and there is one more constraint for each job:

```math
\sum_{t \in S_j} (t + p_j) \, x_{jt} \le z \qquad \forall j
```

## Run it

```bash
uv run python miplib/cumulative_scheduling/gamspy_model.py                         # example, makespan
uv run python miplib/cumulative_scheduling/gamspy_model.py example delay
uv run python miplib/cumulative_scheduling/gamspy_model.py csched-008-raw makespan
```

[example](data/example.dat) is a small instance that we made up, with 8 jobs. The code downloads the ten instances of CuSPLIB when they are first used. They all have about the same size, and they fit the demo license.

## Results

CPLEX proved all these results.

| Instance | Objective | Variables | Constraints | Objective value | Reference value | Type |
|---|---|---|---|---|---|---|
| `example` | Makespan | 177 | 52 | 25 | 25 | Proven |
| `example` | Delay | 176 | 44 | 96 | 96 | Proven |
| `csched-005-raw` | Makespan | 1,449 | 298 | 173 | 173 [1] | Published |
| `csched-005-raw` | Delay | 1,448 | 248 | 74 | 74 [1] | Published |
| `csched-008-raw` | Makespan | 1,285 | 289 | 173 | 173 [2] | Published |
| `csched-007-raw` | Delay | 1,457 | 247 | 351 | 351 [2] | Published |
| `csched-010-raw` | Delay | 1,457 | 248 | 408 | 408 [2] | Published |

For `example`, the tests get the same values with a separate method that tries all orders of the jobs. MIPLIB calls the last three `csched008`, `csched007` and `csched010`.

## Source

- **Problem and data:** CuSPLIB [1]. The page states no license. [instances.csv](instances.csv) has the link to all ten.

References:

1. T. Yunes, [CuSPLIB 1.0: A Library of Single-Machine Cumulative Scheduling Problems](http://moya.bus.miami.edu/~tallys/cusplib/), 2009.
2. MIPLIB 2017, instances [`csched007`](https://miplib.zib.de/instance_details_csched007.html), [`csched008`](https://miplib.zib.de/instance_details_csched008.html) and [`csched010`](https://miplib.zib.de/instance_details_csched010.html).
