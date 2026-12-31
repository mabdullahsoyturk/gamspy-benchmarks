# Two copies of each letter at a fixed distance

In the string `CABACB`, each letter appears twice. There is one character between the two copies of A, two between the copies of B, and three between the copies of C. Find the shortest string like this for the first $`n`$ letters. A hyphen can fill a position without a letter.

This was a puzzle of IBM Research in May 2017, with all 26 letters [2]. MIPLIB has the version with 52 characters, which has no solution [1].

## Formulation

The model is for a given length $`\ell`$.

**Sets**

- $`K`$: letters by their number, so A is 1
- $`P`$: positions, from 1 to $`\ell`$
- $`F \subseteq K \times P`$: letters and positions of the first copy for which the second copy is in the string, so $`p + k + 1 \le \ell`$ (`fits` in the code)

**Variables**

- $`x_{kp} \in \{0, 1\}`$: 1 if the first copy of letter $`k`$ is in position $`p`$ (`first`). The second copy is then in position $`p + k + 1`$.

**Model**

```math
\begin{aligned}
& \sum_{p : (k,p) \in F} x_{kp} = 1 && \forall k \in K \\
& \sum_{k : (k,p) \in F} x_{kp} + \sum_{k : (k,p-k-1) \in F} x_{k,p-k-1} \le 1 && \forall p \in P
\end{aligned}
```

The constraints say, in order:

1. Each letter is placed.
2. A position has at most one letter, which is a first or a second copy.

There is no objective, because every solution is good. The code starts with the length $`2n`$, and adds one position as long as there is no solution.

## Run it

```bash
uv run python miplib/letters_at_fixed_distance/gamspy_model.py       # 26 letters
uv run python miplib/letters_at_fixed_distance/gamspy_model.py 5
```

Both fit the demo license.

## Results

CPLEX proved that there is no shorter string.

| Letters | Variables | Constraints | Length | Reference value | Type |
|---|---|---|---|---|---|
| 3 | 9 | 9 | 6 | 6 [2] | Published |
| 5 | 35 | 16 | 11 | 11 [2] | Published |
| 26 | 1,001 | 79 | 53 | 53 [2] | Published |

The sizes are the ones of the last model. For 26 letters and 52 positions, the model has 975 variables and 78 constraints, as in MIPLIB, and CPLEX finds that it has no solution. The puzzle page [2] proves this by counting even and odd positions.

Without hyphens, these strings are also known as Langford pairings.

## Source

- **Problem:** the puzzle of IBM Research [2]. The number of letters is the only data. So there is no `instances.csv`.

References:

1. MIPLIB 2017, instance [`ponderthis0517-inf`](https://miplib.zib.de/instance_details_ponderthis0517-inf.html).
2. IBM Research, ["Ponder This", May 2017](https://research.ibm.com/haifa/ponderthis/solutions/May2017.html).
