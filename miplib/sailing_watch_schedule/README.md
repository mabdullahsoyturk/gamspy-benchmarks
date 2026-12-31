# Watch schedule for a sailing crew

Eight people sail a ship for 28 watches. Each watch has two or three sailors, and everybody works equally often. Nobody has two watches in a row, and in any six watches in a row, nobody has more than two. Each two sailors share at least one watch. After the last watch, the schedule starts again. Give everybody as many watches as possible.

S. Orlowski made this plan for a trip in 2007 and submitted the model to MIPLIB [1, 2].

## Formulation

**Sets**

- $`I`$: sailors
- $`T`$: watches. After the last one, the schedule starts again.
- $`W_t \subseteq T`$: the six watches that start with $`t`$ (`window` in the code)

**Parameters**

- $`\underline{s}, \overline{s}`$: least and most sailors in a watch, 2 and 3 (`least`, `most`)
- $`b`$: most watches of a sailor in $`W_t`$, 2 (`busy`)

**Variables**

- $`x_{it} \in \{0, 1\}`$: 1 if the sailor is in this watch (`work`)
- $`z_{ijt} \in \{0, 1\}`$ for $`i < j`$: 1 only if both sailors are in this watch (`together`)
- $`k \ge 0`$, integer: number of watches of each sailor (`count`)

**Model**

```math
\begin{aligned}
\max \quad & k \\
\text{s.t.} \quad & \underline{s} \le \sum_{i \in I} x_{it} \le \overline{s} && \forall t \\
& \sum_{t \in T} x_{it} = k && \forall i \\
& x_{it} + x_{i,t+1} \le 1 && \forall i, t \\
& \sum_{u \in W_t} x_{iu} \le b && \forall i, t \\
& 2 z_{ijt} \le x_{it} + x_{jt} && \forall i < j, t \\
& \sum_{t \in T} z_{ijt} \ge 1 && \forall i < j
\end{aligned}
```

The constraints say, in order:

1. Each watch has enough sailors, and not too many.
2. Everybody has the same number of watches.
3. Nobody has two watches in a row.
4. Nobody has too many watches in a short time.
5. Two sailors are only together in a watch if both are in it.
6. Each two sailors share a watch.

**A second model for the upper bound**

CPLEX quickly finds a schedule with 8 watches for everybody, but it takes very long to prove that 9 are impossible. One reason is that the sailors can be exchanged. So the code tests this with a second model, which chooses a whole row of the schedule for each sailor.

With 9 watches, only 140 rows satisfy constraints 3 and 4. Let $`J`$ be these rows, $`J_t`$ the ones with watch $`t`$, and $`D_j`$ the rows that have no watch in common with row $`j`$. The integer variable $`y_j \ge 0`$ is the number of sailors with this row (`choose`), and $`u_j \in \{0, 1\}`$ is 1 if there is one (`use`).

```math
\begin{aligned}
& \sum_{j \in J} y_j = |I| \\
& \underline{s} \le \sum_{j \in J_t} y_j \le \overline{s} && \forall t \\
& y_j \le |I| u_j && \forall j \\
& \sum_{l \in D_j} y_l \le |I| (1 - u_j) && \forall j
\end{aligned}
```

The last constraint says that nobody has a row without a watch in common with a row that is used. This model has no solution, so 8 watches are optimal.

## Run it

```bash
uv run python miplib/sailing_watch_schedule/gamspy_model.py
```

Both models fit the demo license.

## Results

| Instance | Variables | Constraints | Watches | Reference value | Type |
|---|---|---|---|---|---|
| `wachplan` | 1,009 | 1,324 | 8 | 8 [1] | Published |

CPLEX proved this with the second model, which has 280 variables and 337 constraints. MIPLIB lists -8, because it writes the model with a minimum. Its model also fixes the first sailors, to avoid equal solutions.

## Source

- **Problem and data:** the [submission](https://miplib2010.zib.de/contrib/submission2010/sebastian_orlowski/) of S. Orlowski to MIPLIB [2]. It states no license. Only its numbers are used here. There is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

References:

1. MIPLIB 2017, instance [`wachplan`](https://miplib.zib.de/instance_details_wachplan.html).
2. S. Orlowski, model `wachplan.zpl` and its description, 2010. They are on the page of the submission.
