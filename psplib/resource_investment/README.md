# Resource investment

A project consists of jobs that need shared resources while they run, such as machines or workers. The project has a deadline, and the resources have to be bought or hired for the whole project. Find a start time for each job that keeps the deadline and makes the resources as cheap as possible.

This is the opposite of the [single-mode RCPSP](../single_mode_rcpsp/README.md), where the amount of each resource is given and the project should be short. The problem is also called the resource availability cost problem.

## Formulation

As in the single-mode RCPSP, time is divided into periods, and a binary variable says at which time each job starts.

**Sets**

- $`i, j \in J`$: jobs, numbered $`0, \dots, n + 1`$. Jobs $`0`$ and $`n + 1`$ take no time. They mark the start and end of the project.
- $`t, s \in T`$: times $`0, 1, \dots, D`$, where $`D`$ is the deadline
- $`r \in R`$: resources
- $`L`$: pairs $`(i, j)`$ with a time lag from job $`i`$ to job $`j`$ (`linked` in the code)
- $`W_j \subseteq T`$: times at which job $`j`$ can start (`window` in the code)

**Parameters**

- $`d_j`$: number of periods that job $`j`$ takes
- $`l_{ij}`$: time lag. Job $`j`$ starts at least $`l_{ij}`$ periods after job $`i`$ starts.
- $`u_{jr}`$: amount of resource $`r`$ that job $`j`$ uses in every period in which it runs
- $`c_r`$: cost of one unit of resource $`r`$

**Variables**

- $`x_{jt} \in \{0, 1\}`$: 1 if job $`j`$ starts at time $`t`$ (`start` in the code)
- $`y_r \ge 0`$: amount of resource $`r`$ to buy (`capacity` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{r \in R} c_r y_r \\
\text{s.t.} \quad & \sum_{t \in W_j} x_{jt} = 1 && \forall j \in J \\
& \sum_{t \in W_j} t\, x_{jt} \ge \sum_{t \in W_i} t\, x_{it} + l_{ij} && \forall (i, j) \in L \\
& \sum_{j \in J} \sum_{\substack{s \in W_j \\ t - d_j < s \le t}} u_{jr} x_{js} \le y_r && \forall r \in R,\ t \in T
\end{aligned}
```

- **Time lags:** a lag can be negative. If $`l_{ij} = -5`$, job $`i`$ starts at most 5 periods after job $`j`$. So lags can say that two jobs must not be too far apart, and not only that one has to wait for the other.
- **Amounts:** $`y_r`$ doesn't have to be an integer variable. The best value is the largest amount that is used in any period, which is a whole number.
- **Start times:** the data loader finds $`W_j`$ from the longest chains of time lags. A chain from the start of the project gives the earliest start of a job, and a chain to its end gives the latest one that keeps the deadline.

## Run it

```bash
uv run python psplib/resource_investment/gamspy_model.py            # example
uv run python psplib/resource_investment/gamspy_model.py j10-rip1
uv run python psplib/resource_investment/gamspy_model.py j30-rip91
```

These fit the demo license, and so do all projects with 10 jobs. A full license is needed for 16 of the 270 projects with 20 jobs, and for about a quarter of those with 30 jobs.

[example](data/example.sch) is a small project that we made up. The library has 270 projects each with 10, 20 and 30 jobs, in three archives that are listed in [instances.csv](instances.csv) and downloaded when they are first used. Their names have the archive and the number of the project: `j30-rip91` is project 91 with 30 jobs.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality. `j20-rip270` is the larger instance that we gave a time limit of 30 minutes. The number of jobs doesn't count the two that mark the start and end.

| Instance | Jobs | Resources | Deadline | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `example` | 6 | 2 | 11 | 59 | 50 | 48 | 48 | Proven |
| `j10-rip1` | 10 | 1 | 19 | 58 | 55 | 100 | 100 [1] | Published |
| `j10-rip22` | 10 | 5 | 12 | 32 | 101 | 689 | 689 [1] | Published |
| `j10-rip197` | 10 | 3 | 102 | 761 | 342 | 111 | 111 | Proven |
| `j20-rip1` | 20 | 1 | 66 | 499 | 130 | 63 | 63 [2] | Published |
| `j20-rip150` | 20 | 5 | 43 | 246 | 329 | 266 | 266 | Proven |
| `j20-rip270` | 20 | 5 | 72 | 864 | 417 | 218 | 218 | Proven |
| `j30-rip1` | 30 | 1 | 65 | 847 | 186 | 16 | 16 [3] | Published |
| `j30-rip91` | 30 | 1 | 63 | 833 | 181 | 18 | 18 | Proven |

For `example`, the tests get the same cost with a separate method that tries all schedules.

**Projects with 10 jobs:** we solved all 270. The costs are the same as in the library's list [1]. It has 10 values without a proof, such as the one for `j10-rip197`, and those are optimal too.

**Old values:** the lists [1, 2, 3] are from 1998. Without a proof, they have a cost of 222 for `j20-rip270` and 20 for `j30-rip91`, but the optimal costs are 218 and 18. Kreter et al. [4] report that they solved all problems from the literature that were still open, but we found no list of their values.

## Source

- **Instances:** PSPLIB has no files for this problem, but its [data page](https://www.om-db.wi.tum.de/psplib/data.php) links to the [RIP/max library](https://www.imel.tu-clausthal.de/en/about/departments/operations-management-group/research-and-knowledge-transfer/research-areas/project-generator-progen/max-and-psp/max-library/single-mode-resource-investment-problem-rip/max) of TU Clausthal. *Max* stands for the maximal time lags.
- **License:** we found no license on the page of the library.

References:

1. RIP/max library, [lower and upper bounds for 10 jobs](https://www.imel.tu-clausthal.de/fileadmin/Sites/IMEL/Documents/BWL_Produktion_und_Logistik/Benchmark/RIP/benchmarks_j10.txt), from K. Neumann and J. Zimmermann, ["Procedures for resource leveling and net present value problems in project scheduling with general temporal and resource constraints"](https://doi.org/10.1016/S0377-2217(99)00498-1), *European Journal of Operational Research* 127(2) (2000), 425–443.
2. RIP/max library, [lower and upper bounds for 20 jobs](https://www.imel.tu-clausthal.de/fileadmin/Sites/IMEL/Documents/BWL_Produktion_und_Logistik/Benchmark/RIP/benchmarks_j20.txt), from the same article.
3. RIP/max library, [lower and upper bounds for 30 jobs](https://www.imel.tu-clausthal.de/fileadmin/Sites/IMEL/Documents/BWL_Produktion_und_Logistik/Benchmark/RIP/benchmarks_j30.txt), from the same article.
4. S. Kreter, A. Schutt, P. J. Stuckey and J. Zimmermann, ["Mixed-integer linear programming and constraint programming formulations for solving resource availability cost problems"](https://ideas.repec.org/a/eee/ejores/v266y2018i2p472-486.html), *European Journal of Operational Research* 266(2) (2018), 472–486.
