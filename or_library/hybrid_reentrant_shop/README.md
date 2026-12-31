# Hybrid reentrant shop

Jobs are done on two identical machines that share a server. Each job has three steps:

1. **Initialization:** a machine starts the job. This takes the same short time for every job.
2. **Setup:** the server prepares the job. The machine is free during this step.
3. **Processing:** the machine that started the job finishes it.

A machine and the server can only do one thing at a time. The order of the jobs is given, both for initialization and on the server. Decide which machine does each job, so that all jobs are finished as early as possible.

A machine can initialize several jobs in a row before it processes them. These jobs are a *batch*. A machine has to finish all jobs of a batch before it starts the next batch.

The problem comes from a laboratory. The machines are workstations where samples are put on test plates, and the server prints the labels for the plates.

## Formulation

There is always an optimal schedule in which the two machines take turns: one does the first batch, the other the second, and so on [1, Property 1]. So the only decision is where a new batch starts.

**Sets**

- $`j \in J = \{1, \dots, n\}`$: jobs, in the given order

**Parameters**

- $`\delta`$: time to initialize a job (`step` in the code)
- $`s_j`$: time that job $`j`$ needs on the server (`setup` in the code)
- $`p_j`$: processing time of job $`j`$ (`processing` in the code)
- $`H = \sum_{j \in J} (\delta + s_j + p_j)`$: time to do one job after the other (`horizon` in the code)

**Variables**

- $`b_j \in \{0, 1\}`$: 1 if job $`j`$ starts a new batch, on the other machine than job $`j-1`$ (`new_batch` in the code)
- $`I_j \ge 0`$: time when job $`j`$ is initialized (`init_end` in the code)
- $`R_j \ge 0`$: time when job $`j`$ and all later jobs of its batch are initialized (`batch_ready` in the code)
- $`S_j \ge 0`$: time when the server has finished job $`j`$ (`setup_end` in the code)
- $`E_j \ge 0`$: time when job $`j`$ is finished (`end` in the code)
- $`O_j \ge 0`$: time when the machine that doesn't do job $`j`$ has finished the jobs before $`j`$ (`other_free` in the code)
- $`C`$: time when all jobs are finished (`makespan` in the code)

**Model**

```math
\begin{aligned}
\min \quad & C \\
\text{s.t.} \quad & I_j \ge I_{j-1} + \delta && \forall j \in J \\
& I_j \ge O_{j-1} + \delta - H (1 - b_j) && \forall j \in J \\
& S_j \ge I_j + s_j && \forall j \in J \\
& S_j \ge S_{j-1} + s_j && \forall j \in J \\
& R_j \ge I_j && \forall j \in J \\
& R_j \ge R_{j+1} - H b_{j+1} && \forall j \in J \\
& E_j \ge S_j + p_j && \forall j \in J \\
& E_j \ge R_j + p_j && \forall j \in J \\
& E_j \ge E_{j-1} + p_j - H b_j && \forall j \in J \\
& O_j \ge O_{j-1} - H b_j && \forall j \in J \\
& O_j \ge E_{j-1} - H (1 - b_j) && \forall j \in J \\
& C \ge E_j && \forall j \in J \\
& 2 C \ge \sum_{j \in J} (\delta + p_j) \\
& b_1 = 1,\ b_j \in \{0, 1\}
\end{aligned}
```

Terms with $`j - 1`$ are 0 for the first job, and terms with $`j + 1`$ are 0 for the last job.

In this order, the constraints say:

- **Initialization** waits for the job before. If the job starts a new batch, it also waits until its machine is free.
- **Setup** waits for the initialization and for the job before.
- **A batch is ready** when all its jobs are initialized. Job $`j`$ has to wait for job $`j+1`$, unless that job starts a new batch.
- **Processing** waits for the setup, for the batch, and for the job before if that is in the same batch.
- **The other machine** stays the same within a batch. For a new batch, it is the machine that did job $`j-1`$.

A constraint with $`H`$ only matters if the term with $`H`$ is 0. Otherwise its right side is so small that it has no effect.

The last constraint isn't needed for a correct solution, but it helps the solver: two machines share the work of all jobs.

## Run it

```bash
uv run python or_library/hybrid_reentrant_shop/gamspy_model.py              # hrs-10_1-1
uv run python or_library/hybrid_reentrant_shop/gamspy_model.py hrs-50_2-1
```

Both fit the demo license.

[instances.csv](instances.csv) lists the only file, `hrs`. It is an archive of 27 files with 50 instances each. `hrs-10_1-5` is the fifth instance in the file `hrs-10_1`, with 10 jobs. The files have 10, 25 or 50 jobs.

The second number in the name of a file is the ratio of the work for the server to the average work for a machine: `025` means 0.25, and `1` means 1. If the ratio is small, the machines limit the schedule. If it is large, the server does.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance in this table to proven optimality.

| Instance | Jobs | Variables | Constraints | Makespan | Reference value | Type |
|---|---|---|---|---|---|---|
| `hrs-10_025-1` | 10 | 61 | 121 | 844 | 844 | Proven |
| `hrs-10_1-1` | 10 | 61 | 121 | 256 | 256 | Proven |
| `hrs-10_25-1` | 10 | 61 | 121 | 307 | 307 | Proven |
| `hrs-25_05-1` | 25 | 151 | 301 | 1,032 | 1,032 | Proven |
| `hrs-25_1-1` | 25 | 151 | 301 | 657 | 657 | Proven |
| `hrs-25_2-1` | 25 | 151 | 301 | 561 | 561 | Proven |
| `hrs-50_1-1` | 50 | 301 | 601 | 1,108 | 1,108 | Proven |
| `hrs-50_2-1` | 50 | 301 | 601 | 907 | 907 | Proven |

Problems with little work for the server can be harder. For `hrs-50_025-1`, with 50 jobs, CPLEX stopped at a 30-minute limit with a makespan of 4,065 and a lower bound of 4,034.5. That is a gap of 0.75%. This model also has 301 variables and 601 constraints. While checking this result, we also solved the instance with dynamic programming, which gave an optimum of 4,059.

There are no published values for single instances. The paper only lists averages over the 50 instances of a file. One of them is by how many percent schedules without batches are longer than the optimal ones [1, Table 2]. The tests calculate three of these averages, and get the same numbers.

## Source

- **Instances:** [OR-Library, hybrid reentrant shop scheduling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/HybridReentrantShop01.html), under the [MIT license](../DATA_LICENSE). They were contributed by C. A. Glass.
- **Origin:** Chakhlevitch and Glass [1].
- **Formulation:** ours, based on the starting times in Section 3.4 of the paper.

References:

1. K. Chakhlevitch and C. A. Glass, ["Scheduling reentrant jobs on parallel machines with a remote server"](https://doi.org/10.1016/j.cor.2008.11.007), *Computers & Operations Research* 36(9) (2009), 2580–2589. The numbers of properties, sections and tables are those of the [working paper](https://openaccess.city.ac.uk/id/eprint/2374/).
