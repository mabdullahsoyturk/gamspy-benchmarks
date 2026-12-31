# Job shop

A workshop has several machines, and several jobs to do. Each job visits every machine once, in its own fixed order, and needs a known time on each of them. A machine does one job at a time, without interruptions. Find a schedule that finishes all jobs as early as possible.

## Formulation

**Sets**

- $`j \in J`$: jobs
- $`k \in K`$: machines
- $`R`$: moves $`(j, k, k')`$ where job $`j`$ goes from machine $`k`$ to machine $`k'`$ (`route` in the code)

**Parameters**

- $`d_{jk}`$: time that job $`j`$ needs on machine $`k`$ (`duration` in the code)
- $`H`$: the sum of all these times. No good schedule is longer (`horizon` in the code)

**Variables**

- $`s_{jk} \ge 0`$: time when job $`j`$ starts on machine $`k`$ (`start` in the code)
- $`b_{jj'k} \in \{0, 1\}`$: 1 if job $`j`$ is before job $`j'`$ on machine $`k`$, 0 if it is after it. There is one variable for each pair of jobs, with $`j < j'`$ (`before` in the code)
- $`C`$: time when all jobs are finished (`makespan` in the code)

**Model**

```math
\begin{aligned}
\min \quad & C \\
\text{s.t.} \quad & C \ge s_{jk} + d_{jk} && \forall j \in J,\ k \in K \\
& s_{jk'} \ge s_{jk} + d_{jk} && \forall (j, k, k') \in R \\
& s_{j'k} \ge s_{jk} + d_{jk} - H (1 - b_{jj'k}) && \forall j < j',\ k \in K \\
& s_{jk} \ge s_{j'k} + d_{j'k} - H b_{jj'k} && \forall j < j',\ k \in K \\
& C \ge \sum_{j \in J} d_{jk} && \forall k \in K \\
& s_{jk} \ge 0,\ b_{jj'k} \in \{0, 1\}
\end{aligned}
```

The second constraint keeps the steps of a job in order. The next two make sure that a machine does one job at a time: for each pair of jobs, one of them must wait for the other. $`H`$ is so large that the other constraint of the pair has no effect.

The last constraint isn't needed for a correct solution, but it helps the solver. A machine needs time for all jobs, so no schedule can be shorter.

## Run it

```bash
uv run python or_library/job_shop/gamspy_model.py        # ft06
uv run python or_library/job_shop/gamspy_model.py la01
```

Both fit the demo license.

[instances.csv](instances.csv) lists the only instance file, `jobshop1`. It contains 82 instances with 6 to 50 jobs and 5 to 20 machines. The file numbers the machines from 0. The loader numbers them from 1.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality. The tests solve all of them except `ft10`, which takes too long for a pipeline.

| Instance | Jobs | Machines | Variables | Constraints | Makespan | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `ft06` | 6 | 6 | 127 | 252 | 55 | 55 [1] | Published |
| `la01` | 10 | 5 | 276 | 545 | 666 | 666 [1] | Published |
| `la05` | 10 | 5 | 276 | 545 | 593 | 593 [1] | Published |
| `ft10` | 10 | 10 | 551 | 1,100 | 930 | 930 [1] | Published |

## Source

- **Instances:** [OR-Library, job shop scheduling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/jobshopinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by D. C. Mattfeld and R. J. M. Vaessens.
- **Origin:** `ft06` and `ft10` are from H. Fisher and G. L. Thompson, "Probabilistic learning combinations of local job-shop scheduling rules", in *Industrial Scheduling* (1963), 225–251. The instances that start with `la` are from S. Lawrence, *Resource constrained project scheduling: an experimental investigation of heuristic scheduling techniques (Supplement)*, Carnegie-Mellon University (1984). The [data file](data/jobshop1.txt) lists the sources of the others.
- **Formulation:** A. S. Manne, ["On the Job-Shop Scheduling Problem"](https://doi.org/10.1287/opre.8.2.219), *Operations Research* 8(2) (1960), 219–223.

References:

1. [tamy0612/JSPLIB](https://github.com/tamy0612/JSPLIB), `instances.json`.
