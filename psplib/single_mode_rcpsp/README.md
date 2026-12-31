# Single-mode RCPSP

The resource-constrained project scheduling problem: a project consists of jobs. Each job takes a fixed number of periods, uses fixed amounts of shared resources while it runs, and may have to wait for other jobs to end. Find start times that finish the project as early as possible without using more of a resource than is available.

*Single-mode* means that there is only one way to do each job. In the multi-mode version, a job can for example be done faster by using more resources.

## Formulation

Time is divided into periods, and a binary variable says at which time each job starts [1].

**Sets**

- $`i, j \in J`$: jobs, numbered $`1, \dots, n`$. Jobs $`1`$ and $`n`$ take no time. They mark the start and end of the project.
- $`t, s \in T`$: times $`0, 1, \dots, H`$
- $`r \in R`$: resources
- $`P`$: pairs $`(i, j)`$ where job $`i`$ must end before job $`j`$ starts
- $`W_j \subseteq T`$: times at which job $`j`$ can start (`window` in the code)

**Parameters**

- $`d_j`$: number of periods that job $`j`$ takes
- $`u_{jr}`$: amount of resource $`r`$ that job $`j`$ uses in every period in which it runs
- $`c_r`$: amount of resource $`r`$ available in every period

**Variables**

- $`x_{jt} \in \{0, 1\}`$: 1 if job $`j`$ starts at time $`t`$ (`start` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{t \in W_n} t\, x_{nt} \\
\text{s.t.} \quad & \sum_{t \in W_j} x_{jt} = 1 && \forall j \in J \\
& \sum_{t \in W_j} t\, x_{jt} \ge \sum_{t \in W_i} t\, x_{it} + d_i && \forall (i, j) \in P \\
& \sum_{j \in J} \sum_{\substack{s \in W_j \\ t - d_j < s \le t}} u_{jr} x_{js} \le c_r && \forall r \in R,\ t \in T
\end{aligned}
```

The last constraint adds up the jobs that are running at time $`t`$, which are the ones that started at most $`d_j - 1`$ periods earlier.

## Keeping the model small

The number of variables grows with the number of times $`H`$. PSPLIB's files suggest a safe value, which is the time needed to do all jobs one after another: 158 periods for `j301_1`. Two steps in the data loader avoid most of those variables:

1. [schedule.py](schedule.py) builds a schedule that works, by starting the jobs one by one, each as early as possible. The optimum can't be later than its end, so that end is used as $`H`$. For `j301_1` it is 46.
2. $`W_j`$ leaves out times that are too early for the jobs before $`j`$, or too late for the jobs after it to end by $`H`$.

## Run it

```bash
uv run python psplib/single_mode_rcpsp/gamspy_model.py          # example
uv run python psplib/single_mode_rcpsp/gamspy_model.py j301_1
uv run python psplib/single_mode_rcpsp/gamspy_model.py j601_2
```

These fit the demo license, but `j902_1` and `j1205_1` need a full license. [example](data/example.sm) is a small instance that we made up.

A name of PSPLIB consists of the number of jobs, the group and the number within the group: `j601_2` is the second instance of group 1 with 60 jobs. There are 480 instances with 30, 60 and 90 jobs each and 600 with 120. PSPLIB offers them as four archives, which are listed in [instances.csv](instances.csv) and downloaded when they are first used.

How hard an instance is depends on more than its size. `j3037_1`, with 30 jobs, takes far longer to solve than `j1205_1`, with 120.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality. The number of jobs doesn't count the two that mark the start and end.

| Instance | Jobs | First schedule | Variables | Constraints | Project length | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `example` | 10 | 22 | 144 | 89 | 18 | 18 | Proven |
| `j301_1` | 30 | 46 | 490 | 239 | 43 | 43 [2] | Published |
| `j301_2` | 30 | 48 | 490 | 245 | 47 | 47 [2] | Published |
| `j601_2` | 60 | 70 | 1,085 | 398 | 68 | 68 [3, 4] | Published |
| `j902_1` | 90 | 96 | 3,317 | 605 | 96 | 96 [3, 4] | Published |
| `j1205_1` | 120 | 92 | 3,325 | 653 | 92 | 92 [3, 4] | Published |

For `example`, the tests get the same length with a separate method that tries all orders of the jobs. PSPLIB lists the 30-job values as optimal. For its larger instances it lists the best known solution [3] and a lower bound [4] separately. Those are equal for the ones above, so the values are optimal.

## Source

- **Instances:** [PSPLIB](https://www.om-db.wi.tum.de/psplib/getdata.php?mode=sm), R. Kolisch and A. Sprecher, ["PSPLIB - A project scheduling problem library"](https://doi.org/10.1016/S0377-2217(96)00170-1), *European Journal of Operational Research* 96 (1997), 205–216.
- **License:** we found no license on the PSPLIB site.

References:

1. A. A. B. Pritsker, L. J. Watters and P. M. Wolfe, ["Multiproject Scheduling with Limited Resources: A Zero-One Programming Approach"](https://doi.org/10.1287/mnsc.16.1.93), *Management Science* 16 (1969), 93–108.
2. PSPLIB, [optimal solutions for 30 jobs](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=j30&mode=sm&type=opt), by E. Demeulemeester and W. Herroelen.
3. PSPLIB, best known solutions for [60](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=j60&mode=sm&type=hrs), [90](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=j90&mode=sm&type=hrs) and [120](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=j120&mode=sm&type=hrs) jobs.
4. PSPLIB, lower bounds for [60](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=j60&mode=sm&type=lb), [90](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=j90&mode=sm&type=lb) and [120](https://www.om-db.wi.tum.de/psplib/download_solution.php?set=j120&mode=sm&type=lb) jobs.
