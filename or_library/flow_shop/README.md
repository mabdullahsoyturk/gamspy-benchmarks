# Flow shop

Several jobs go through the same machines, in the same order. Each job needs a known time on each machine, and a machine does one job at a time. All machines do the jobs in the same order. Find the order that finishes all jobs as early as possible.

This is also called the *permutation* flow shop problem. In the general flow shop problem, jobs can overtake each other between two machines.

## Formulation

**Sets**

- $`j \in J`$: jobs
- $`p \in P = \{1, \dots, |J|\}`$: positions in the order of jobs
- $`k \in K`$: machines, numbered in the order in which jobs use them

**Parameters**

- $`d_{jk}`$: time that job $`j`$ needs on machine $`k`$ (`duration` in the code)

**Variables**

- $`x_{jp} \in \{0, 1\}`$: 1 if job $`j`$ has position $`p`$ (`assign` in the code)
- $`e_{pk} \ge 0`$: time when the job at position $`p`$ is finished on machine $`k`$ (`end` in the code)
- $`C`$: time when all jobs are finished (`makespan` in the code)

**Model**

```math
\begin{aligned}
\min \quad & C \\
\text{s.t.} \quad & \sum_{p \in P} x_{jp} = 1 && \forall j \in J \\
& \sum_{j \in J} x_{jp} = 1 && \forall p \in P \\
& e_{pk} \ge e_{p-1,k} + \sum_{j \in J} d_{jk} x_{jp} && \forall p \in P,\ k \in K \\
& e_{pk} \ge e_{p,k-1} + \sum_{j \in J} d_{jk} x_{jp} && \forall p \in P,\ k \in K \\
& C \ge e_{pk} && \forall p \in P,\ k \in K \\
& x_{jp} \in \{0, 1\},\ e_{pk} \ge 0
\end{aligned}
```

The first two constraints give each job one position. The sum in the next two is the time that the job at position $`p`$ needs on machine $`k`$. This job has to wait until the machine has finished the job before it, and until it is finished on the machine before. For the first position and the first machine, there is nothing to wait for: $`e_{0k} = e_{p0} = 0`$.

## Run it

```bash
uv run python or_library/flow_shop/gamspy_model.py        # car1
uv run python or_library/flow_shop/gamspy_model.py car8
```

Both fit the demo license.

[instances.csv](instances.csv) lists the only file, `flowshop1`. It contains 31 instances with 7 to 100 jobs and 4 to 20 machines. The file numbers the machines from 0. The loader numbers them from 1.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality.

| Instance | Jobs | Machines | Variables | Constraints | Makespan | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `car1` | 11 | 5 | 177 | 187 | 7,038 | 7,038 | Proven |
| `car5` | 10 | 6 | 161 | 200 | 7,720 | 7,720 | Proven |
| `car7` | 7 | 7 | 99 | 161 | 6,590 | 6,590 | Proven |
| `car8` | 8 | 8 | 129 | 208 | 8,366 | 8,366 | Proven |
| `reC01` | 20 | 5 | 501 | 340 | 1,247 | 1,247 | Proven |
| `reC07` | 20 | 10 | 601 | 640 | 1,566 | 1,566 | Proven |

OR-Library lists no optimal values. Ours are the same as the best known values in Table 2 of [Zou, Rajora and Liang (2021)](https://www.mdpi.com/2076-3417/11/8/3388).

## Source

- **Instances:** [OR-Library, flow shop scheduling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/flowshopinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by D. C. Mattfeld and R. J. M. Vaessens.
- **Origin:** the instances that start with `car` are from J. Carlier, "Ordonnancements à contraintes disjonctives", *R.A.I.R.O. Recherche opérationnelle/Operations Research* 12 (1978), 333–351. Those that start with `reC` are from C. R. Reeves, ["A genetic algorithm for flowshop sequencing"](https://doi.org/10.1016/0305-0548(93)E0014-K), *Computers & Operations Research* 22(1) (1995), 5–13. The [data file](data/flowshop1.txt) lists the source of the others.
- **Formulation:** a standard model, which gives each job a position in the order.
