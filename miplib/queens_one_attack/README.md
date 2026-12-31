# Queens that attack at most one other queen

Place as many queens as possible on a board with $`n`$ rows and $`n`$ columns, so that each queen attacks at most one other queen. A queen attacks along its row, its column and both diagonals.

This was a puzzle of IBM Research in August 2008 [2]. MIPLIB has it for a board with 30 rows [1].

## Formulation

**Sets**

- $`R, C`$: rows and columns
- $`D`$: directions, which are row, column, and the diagonals that go up and down
- $`K = D \cup \{\text{none}\}`$: how a queen attacks another one
- $`N`$: numbers of the lines in one direction
- $`L_{dn}`$: squares on line $`n`$ in direction $`d`$ (`on` in the code)

**Variables**

- $`x_{rck} \in \{0, 1\}`$: 1 if there is a queen on this square, and it attacks another queen in direction $`k`$, or none (`queen`)
- $`p_{dn} \in \{0, 1\}`$: 1 if two queens on this line attack each other (`pair`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{r \in R} \sum_{c \in C} \sum_{k \in K} x_{rck} \\
\text{s.t.} \quad & \sum_{(r,c) \in L_{dn}} x_{rcd} = 2 p_{dn} && \forall d \in D, n \in N \\
& \sum_{(r,c) \in L_{dn}} \sum_{k \in K \setminus \{d\}} x_{rck} + p_{dn} \le 1 && \forall d \in D, n \in N
\end{aligned}
```

The constraints say, in order:

1. The queens that attack each other along a line are two.
2. A line has either one such pair, or at most one other queen.

It doesn't matter that a queen can stand between two others. It would then attack both, which isn't allowed.

**Why the model has the direction of the attack**

A simpler model only has one variable for each square. Then the constraint "a queen attacks at most one other" needs a large constant, and the solver can't prove much: MIPLIB lists its instance as hard. Here, the constraints of all rows and columns together give at most $`4n/3`$ queens, even without integer variables. This is the bound that the solution of the puzzle [2] proves by counting.

## Run it

```bash
uv run python miplib/queens_one_attack/gamspy_model.py       # 8 rows
uv run python miplib/queens_one_attack/gamspy_model.py 30
```

A board with 8 rows fits the demo license, and the one with 30 rows needs a full license.

## Results

CPLEX proved that these solutions are optimal.

| Rows | Variables | Constraints | Queens | Reference value | Type |
|---|---|---|---|---|---|
| 8 | 380 | 120 | 10 | 10 [2] | Published |
| 12 | 812 | 184 | 16 | 16 | Proven |
| 30 | 4,736 | 472 | 40 | 40 [1] | Published |

MIPLIB lists -40, because it writes the model with a minimum.

## Source

- **Problem:** the puzzle of IBM Research [2]. The number of rows is the only data. So there is no `instances.csv`.

References:

1. MIPLIB 2017, instance [`queens-30`](https://miplib.zib.de/instance_details_queens-30.html).
2. IBM Research, ["Ponder This", August 2008](https://research.ibm.com/haifa/ponderthis/solutions/August2008.html).
