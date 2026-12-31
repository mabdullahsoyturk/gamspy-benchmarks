# Open shop

A workshop has several machines, and several jobs to do. Each job needs a known time on every machine, but the order of the machines doesn't matter. A machine does one job at a time, and a job is on one machine at a time. Find a schedule that finishes all jobs as early as possible.

In the [job shop problem](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/jobshopinfo.html), the order of the machines is fixed for each job.

## Formulation

**Sets**

- $`j \in J`$: jobs
- $`k \in K`$: machines

**Parameters**

- $`d_{jk}`$: time that job $`j`$ needs on machine $`k`$ (`duration` in the code)
- $`H`$: length of a known schedule (`horizon` in the code)

**Variables**

- $`s_{jk} \ge 0`$: time when job $`j`$ starts on machine $`k`$ (`start` in the code)
- $`a_{jj'k} \in \{0, 1\}`$, for $`j < j'`$: 1 if machine $`k`$ does job $`j`$ before job $`j'`$, 0 if after it (`job_before` in the code)
- $`b_{jkk'} \in \{0, 1\}`$, for $`k < k'`$: 1 if job $`j`$ is on machine $`k`$ before machine $`k'`$, 0 if after it (`machine_before` in the code)
- $`C \le H`$: time when all jobs are finished (`makespan` in the code)

**Model**

```math
\begin{aligned}
\min \quad & C \\
\text{s.t.} \quad & C \ge s_{jk} + d_{jk} && \forall j \in J,\ k \in K \\
& s_{j'k} \ge s_{jk} + d_{jk} - H (1 - a_{jj'k}) && \forall j < j',\ k \in K \\
& s_{jk} \ge s_{j'k} + d_{j'k} - H a_{jj'k} && \forall j < j',\ k \in K \\
& s_{jk'} \ge s_{jk} + d_{jk} - H (1 - b_{jkk'}) && \forall j \in J,\ k < k' \\
& s_{jk} \ge s_{jk'} + d_{jk'} - H b_{jkk'} && \forall j \in J,\ k < k' \\
& C \ge \sum_{j \in J} d_{jk} && \forall k \in K \\
& C \ge \sum_{k \in K} d_{jk} && \forall j \in J \\
& s_{jk} \ge 0,\ a_{jj'k}, b_{jkk'} \in \{0, 1\}
\end{aligned}
```

The second and third constraint make sure that a machine does one job at a time: for each pair of jobs, one of them must wait for the other. $`H`$ is so large that the other constraint of the pair has no effect. The next two do the same for the machines that a job visits.

The last two constraints aren't needed for a correct solution, but they help the solver. A machine needs time for all jobs, and a job needs time on all machines.

## Run it

```bash
uv run python or_library/open_shop/gamspy_model.py                  # openshop-4x4-1
uv run python or_library/open_shop/gamspy_model.py openshop-5x5-1
```

Both fit the demo license.

[instances.csv](instances.csv) lists the only file, `openshop`. It has 60 problems: ten each with 4, 5, 7, 10, 15 and 20 jobs and as many machines. `openshop-5x5-1` is the first problem with 5 jobs and 5 machines.

The file doesn't contain the times. It has a PASCAL program that makes them with a random number generator, and two seeds for each problem. [data_loader.py](data_loader.py) does the same in Python. The tests compare it with an example in the file. The file also has the length of a known schedule for each problem, which the model uses as $`H`$.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality.

| Problem | Jobs | Machines | Variables | Constraints | Makespan | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `openshop-4x4-1` | 4 | 4 | 65 | 120 | 193 | 193 [1] | Published |
| `openshop-4x4-2` | 4 | 4 | 65 | 120 | 236 | 236 [1] | Published |
| `openshop-4x4-10` | 4 | 4 | 65 | 120 | 217 | 217 [1] | Published |
| `openshop-5x5-1` | 5 | 5 | 126 | 235 | 300 | 300 [1] | Published |
| `openshop-5x5-10` | 5 | 5 | 126 | 235 | 326 | 326 [1] | Published |
| `openshop-7x7-1` | 7 | 7 | 344 | 651 | 435 | 435 [2] | Published |
| `openshop-10x10-1` | 10 | 10 | 1,001 | 1,920 | 637 | 637 [2] | Published |

For the last two problems, the best schedules in the file have the lengths 438 and 645. Better ones were found later [2].

## Source

- **Instances:** [OR-Library, open shop scheduling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/openshopinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** E. Taillard, ["Benchmarks for basic scheduling problems"](https://doi.org/10.1016/0377-2217(93)90182-M), *European Journal of Operational Research* 64(2) (1993), 278–285.
- **Formulation:** a standard model, like the one of A. S. Manne, ["On the Job-Shop Scheduling Problem"](https://doi.org/10.1287/opre.8.2.219), *Operations Research* 8(2) (1960), 219–223, for the job shop problem.

References:

1. OR-Library, [`openshop`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/openshop.txt). A star marks optimal values.
2. A. Malapert, H. Cambazard, C. Guéret, N. Jussien, A. Langevin and L.-M. Rousseau, ["An Optimal Constraint Programming Approach to the Open-Shop Problem"](https://doi.org/10.1287/ijoc.1100.0446), *INFORMS Journal on Computing* 24(2) (2012), 228–244, Table 3.
