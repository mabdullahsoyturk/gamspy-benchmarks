# Flexible job shop scheduling

Each job has tasks that must be done in a given order. A task can use one of several machines, and its duration depends on the machine. A machine can do one task at a time. Choose a machine and a start time for each task so that all jobs end as early as possible.

In the usual [job shop problem](../../or_library/job_shop/README.md), each task has only one machine. The instances here are from the MiniZinc benchmarks, and MIPLIB has one of them [1, 2].

## Formulation

**Sets**

- $`I`$: tasks
- $`K_i`$: machines that task $`i`$ can use (`can` in the code)
- $`F`$: pairs $`(i, j)`$ in which $`j`$ is the next task of the job after $`i`$ (`follows`)
- $`P`$: pairs $`(i, j)`$ of tasks from different jobs that can use the same machine, each pair only once (`pair`)

**Parameters**

- $`p_{ik}`$: duration of the task on this machine (`duration`)
- $`H`$: end of the schedule if all tasks are done one after the other, each on its slowest machine (`horizon`)

**Variables**

- $`s_i \ge 0`$: start of the task (`start`)
- $`x_{ik} \in \{0, 1\}`$: 1 if the task uses the machine (`use`)
- $`y_{ij} \in \{0, 1\}`$ for $`(i, j) \in P`$: 1 if task $`i`$ is before task $`j`$, 0 if it is after it (`first`)
- $`z \in [0, H]`$: end of the last job (`makespan`)

**Model**

```math
\begin{aligned}
\min \quad & z \\
\text{s.t.} \quad & \sum_{k \in K_i} x_{ik} = 1 && \forall i \\
& s_j \ge s_i + \sum_{k \in K_i} p_{ik} x_{ik} && \forall (i, j) \in F \\
& s_i + \sum_{k \in K_i} p_{ik} x_{ik} \le z && \forall i \\
& s_i + p_{ik} \le s_j + H (3 - y_{ij} - x_{ik} - x_{jk}) && \forall (i, j) \in P,\ k \in K_i \cap K_j \\
& s_j + p_{jk} \le s_i + H (2 + y_{ij} - x_{ik} - x_{jk}) && \forall (i, j) \in P,\ k \in K_i \cap K_j
\end{aligned}
```

The constraints say, in order:

1. Each task uses one machine.
2. A task starts after the one before it in the job ends.
3. The makespan is the end of the last task.
4. If both tasks use the machine and $`y_{ij} = 1`$, task $`i`$ ends before $`j`$ starts.
5. If both tasks use the machine and $`y_{ij} = 0`$, task $`j`$ ends before $`i`$ starts.

## Run it

```bash
uv run python miplib/flexible_job_shop/gamspy_model.py           # easy01
uv run python miplib/flexible_job_shop/gamspy_model.py easy02
```

The instances `easy01` and `med10` fit the demo license. The code downloads all instances except `easy01` when they are first used.

## Results

CPLEX proved the first three results. It didn't find the optimum of `hard19` in 15 minutes.

| Instance | Jobs | Tasks | Machines | Variables | Constraints | Makespan | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `easy01` (`fjspeasy01i`) | 3 | 9 | 4 | 50 | 78 | 253 | 253 [1] | Published |
| `easy02` | 10 | 29 | 7 | 611 | 5,369 | 11 | 11 | Proven |
| `med10` | 10 | 100 | 12 | 671 | 1,370 | 908 | 908 | Proven |
| `hard19` | 10 | 60 | 6 | 1,561 | 4,480 | 5,013 | 4,037 to 5,013 | Bounded |

In MIPLIB, `fjspeasy01i` has 17,847 variables, because it comes from a model for other solvers that was translated automatically.

## Source

- **Problem and data:** the problem `fjsp` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/fjsp) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all five instances.

References:

1. MIPLIB 2017, instance [`fjspeasy01i`](https://miplib.zib.de/instance_details_fjspeasy01i.html).
2. A. Schutt, model `fjsp`, 2013. It is in the MiniZinc benchmarks.
