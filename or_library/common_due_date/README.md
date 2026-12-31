# Common due date

Jobs are done one after the other on one machine. They all have the same due date. A job that is finished before the due date costs something for each time period it is early. A job that is finished after it costs something for each period it is late. Find the schedule with the lowest total cost.

This is the *restrictive* version of the problem: the due date can be so early that not all jobs fit before it.

## Formulation

Time is divided into periods of equal length. Period $`t`$ goes from time $`t`$ to time $`t + 1`$.

**Sets**

- $`j \in J`$: jobs
- $`t \in T = \{0, \dots, H - 1\}`$: time periods

**Parameters**

- $`d`$: due date (`due` in the code)
- $`p_j`$: number of periods that job $`j`$ takes (`time` in the code)
- $`a_j`$, $`b_j`$: cost of job $`j`$ for each period it is early or late (`early_cost` and `late_cost` in the code)
- $`H = d + \sum_{j \in J} p_j`$: end of the last period (`horizon` in the code)
- $`c_{jt} = a_j \max(d - t - p_j, 0) + b_j \max(t + p_j - d, 0)`$: cost if job $`j`$ starts in period $`t`$ (`cost` in the code)

**Variables**

- $`x_{jt} \in \{0, 1\}`$: 1 if job $`j`$ starts in period $`t`$, for $`t + p_j \le H`$ (`start` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{j \in J} \sum_{t \in T} c_{jt} x_{jt} \\
\text{s.t.} \quad & \sum_{t \in T} x_{jt} = 1 && \forall j \in J \\
& \sum_{j \in J} \sum_{s \in T:\ t - p_j < s \le t} x_{js} \le 1 && \forall t \in T \\
& x_{jt} \in \{0, 1\}
\end{aligned}
```

The first constraint starts each job once. The second one allows at most one running job in each period: a job is running in period $`t`$ if it started in $`t`$ or less than $`p_j`$ periods before.

The last period can be chosen like this because it never helps to wait between two jobs, or to start the first job after the due date.

## Run it

```bash
uv run python or_library/common_due_date/gamspy_model.py               # sch10-1-0.4, fits the demo license
uv run python or_library/common_due_date/gamspy_model.py sch20-1-0.2   # needs a full license
```

[instances.csv](instances.csv) lists seven files with 10, 20, 50, 100, 200, 500 and 1,000 jobs. Each file has ten lists of jobs. Each list is used with four due dates: 0.2, 0.4, 0.6 and 0.8 times the time that all jobs take together, rounded down. `sch10-3-0.4` is the third list in `sch10` with the second due date.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem in this table to proven optimality. OR-Library lists upper bounds, and marks some of those for 10 jobs as optimal.

| Problem | Jobs | Due date | Variables | Constraints | Cost | Reference value | Type | Listed upper bound |
|---|---|---|---|---|---|---|---|---|
| `sch10-1-0.2` | 10 | 23 | 1,284 | 149 | 1,936 | 1,936 | Proven | 1,936 |
| `sch10-1-0.4` | 10 | 46 | 1,514 | 172 | 1,025 | 1,025 | Proven | 1,025 |
| `sch10-1-0.6` | 10 | 69 | 1,744 | 195 | 841 | 841 [1] | Published | 841, optimal |
| `sch10-1-0.8` | 10 | 92 | 1,974 | 218 | 818 | 818 [1] | Published | 818, optimal |
| `sch10-2-0.4` | 10 | 51 | 1,681 | 190 | 615 | 615 [1] | Published | 615, optimal |
| `sch20-1-0.2` | 20 | 43 | 5,003 | 280 | 4,394 | 4,394 | Proven | 4,431 |
| `sch20-1-0.8` | 20 | 173 | 7,603 | 410 | 2,986 | 2,986 | Proven | 2,986 |
| `sch50-1-0.2` | 50 | 109 | 32,401 | 708 | 40,697 | 40,697 | Proven | 42,363 |
| `sch50-1-0.8` | 50 | 439 | 48,901 | 1,038 | 17,934 | 17,934 | Proven | 17,990 |
| `sch100-1-0.2` | 100 | 227 | 135,264 | 1,463 | 145,516 | 145,516 | Proven | 156,103 |

Some of our costs are lower than the listed ones, because those are only upper bounds. On the page, the first two values for the seventh list with 20 jobs are misprinted as "11,10" and "16,357". They are probably meant to be 11,101 and 6,357.

The model grows quickly with the number of jobs, because it has a variable for each job and each period.

## Source

- **Instances:** [OR-Library, common due date scheduling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/schinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by D. Biskup and M. Feldmann.
- **Origin:** D. Biskup and M. Feldmann, ["Benchmarks for scheduling on a single machine against restrictive and unrestrictive common due dates"](https://doi.org/10.1016/S0305-0548(00)00008-3), *Computers & Operations Research* 28(8) (2001), 787–801.
- **Formulation:** a standard time-indexed model for problems with one machine.

References:

1. [OR-Library's page](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/schinfo.html), "Upper bounds for 280 instances".
