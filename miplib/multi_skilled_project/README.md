# Multi-skilled project scheduling

A project has tasks, and some of them must wait for others. Each task needs a number of workers with certain skills. A worker has one or more skills, and can only be in one task at a time. Choose the start of each task and its workers so that the project ends as early as possible.

A worker in a task counts for all skills that this worker has. The instances are from the MiniZinc benchmarks, and MIPLIB has two of them [1, 2].

## Formulation

**Sets**

- $`I`$: tasks
- $`W`$: workers
- $`S`$: skills
- $`W_s \subseteq W`$: workers with skill $`s`$ (`knows` in the code)
- $`W_i \subseteq W`$: workers with a skill that task $`i`$ needs (`useful`)
- $`A`$: pairs $`(i, j)`$ in which task $`j`$ must wait for task $`i`$ (`order`)
- $`B`$: pairs $`(i, j)`$ of different tasks that can be in any order. So none of them must wait for the other one, also not over other tasks (`any_order`).
- $`C \subseteq B`$: pairs that need more workers with some skill than there are (`conflict`)

**Parameters**

- $`p_i`$: duration (`duration`)
- $`n_{is}`$: number of workers with skill $`s`$ that the task needs (`need`)
- $`e_i`$: earliest start, because of the tasks before it (`earliest`)
- $`H`$: end of the project if all tasks are done one after the other (`horizon`)

**Variables**

- $`t_i \ge e_i`$: start of the task (`start`)
- $`x_{wi} \in \{0, 1\}`$ for $`w \in W_i`$: 1 if the worker is in the task (`work`)
- $`y_{ij} \in \{0, 1\}`$ for $`(i, j) \in B`$: 1 only if task $`i`$ ends before $`j`$ starts (`before`)
- $`z \in [0, H]`$: end of the project (`makespan`)

**Model**

```math
\begin{aligned}
\min \quad & z \\
\text{s.t.} \quad & t_i + p_i \le z && \forall i \\
& t_i + p_i \le t_j && \forall (i, j) \in A \\
& \sum_{w \in W_s \cap W_i} x_{wi} \ge n_{is} && \forall i, s : n_{is} > 0 \\
& t_i + p_i \le t_j + H (1 - y_{ij}) && \forall (i, j) \in B \\
& y_{ij} + y_{ji} \le 1 && \forall (i, j) \in B,\ i < j \\
& x_{wi} + x_{wj} \le 1 + y_{ij} + y_{ji} && \forall (i, j) \in B,\ i < j,\ w \in W_i \cap W_j \\
& \sum_{i : w \in W_i} p_i x_{wi} \le z && \forall w \\
& y_{ij} + y_{ji} \ge 1 && \forall (i, j) \in C,\ i < j
\end{aligned}
```

The constraints say, in order:

1. The project ends after all tasks.
2. A task waits for the tasks before it.
3. A task has enough workers with each skill.
4. If $`y_{ij} = 1`$, task $`i`$ ends before $`j`$ starts.
5. At most one of two tasks is first.
6. If a worker is in two tasks, they are not at the same time.
7. The tasks of a worker don't take longer than the whole project.
8. Two tasks that need too many workers together are not at the same time.

The fifth one and the last two follow from the others. The seventh one gives a much better lower bound.

## Run it

```bash
uv run python miplib/multi_skilled_project/gamspy_model.py           # medium_02
uv run python miplib/multi_skilled_project/gamspy_model.py hard_01
```

All six instances fit the demo license. The code downloads them when they are first used, except for `medium_02`.

## Results

CPLEX proved all these results.

| Instance | Tasks | Workers | Variables | Constraints | Makespan | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `medium_02` | 14 | 6 | 165 | 352 | 15 | 15 | Proven |
| `medium_05` | 20 | 8 | 353 | 997 | 18 | 18 | Proven |
| `easy_01` | 20 | 9 | 299 | 679 | 26 | 26 | Proven |
| `hard_01` | 25 | 2 | 503 | 1,094 | 35 | 35 [1] | Published |
| `hard_03` | 30 | 6 | 740 | 1,761 | 30 | 30 [1] | Published |

The instances `hard_01` and `hard_03` are `mspsphard01i` and `mspsphard03i` in MIPLIB. There they have 21,531 and 32,266 variables, because they come from a model for other solvers that was translated automatically.

## Source

- **Problem and data:** the problem `mspsp` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/mspsp) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all six instances. The files of `easy_01` and `medium_03` are the same.

References:

1. MIPLIB 2017, instances [`mspsphard01i`](https://miplib.zib.de/instance_details_mspsphard01i.html) and [`mspsphard03i`](https://miplib.zib.de/instance_details_mspsphard03i.html).
2. MiniZinc benchmarks, problem `mspsp`.
