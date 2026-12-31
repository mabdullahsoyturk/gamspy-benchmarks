# Maximum determinant of a binary matrix

Each entry of a square matrix is 0 or 1. Choose the entries so that the determinant is as large as possible.

These are the instances `hadamard` of MINLPLib [1], which are from the POLIP collection [2]. The problem is named after Hadamard, who proved an upper bound on the determinant.

## Formulation

An instance only has the size $`n`$ of the matrix. MINLPLib writes the determinant as a polynomial of degree $`n`$. The model here builds it row by row instead. It has a variable for the determinant of each group of columns $`S`$ with the first $`|S|`$ rows. The last of these rows gives the determinant from smaller groups.

**Sets**

- $`i \in I = \{1, \dots, n\}`$: rows
- $`j \in J = \{1, \dots, n\}`$: columns
- $`S \subseteq J`$: groups of columns (`c` in the code)

**Parameters**

- $`\sigma_{Sj} \in \{-1, 1\}`$: sign of column $`j`$ in the last row of the group (`sign`)
- $`u_S`$: upper bound on the determinant by Hadamard, for $`k = |S|`$ (`limit`)

```math
u_S = \left\lfloor \frac{(k+1)^{(k+1)/2}}{2^k} \right\rfloor
```

**Variables**

- $`a_{ij} \in \{0, 1\}`$: entries of the matrix (`entry`)
- $`D_S \in [-u_S, u_S]`$: determinant of the group (`minor`), with $`D_\emptyset = 1`$
- $`p_{Sj}`$: product of an entry and a smaller determinant (`product`)

**Model**

```math
\begin{aligned}
\max \quad & D_J \\
\text{s.t.} \quad & D_S = \sum_{j \in S} \sigma_{Sj}\, p_{Sj} && \forall S \ne \emptyset \\
& -u_{S'} a_{ij} \le p_{Sj} \le u_{S'} a_{ij} && \forall S,\ j \in S \\
& D_{S'} - u_{S'} (1 - a_{ij}) \le p_{Sj} \le D_{S'} + u_{S'} (1 - a_{ij}) && \forall S,\ j \in S
\end{aligned}
```

In the last two constraints, $`i = |S|`$ is the last row of the group, and $`S' = S \setminus \{j\}`$ is the group without the column. They make the product 0 if the entry is 0, and equal to the smaller determinant if the entry is 1. The model is linear and exact.

## Run it

```bash
uv run python minlplib/maximum_determinant/gamspy_model.py      # size 5
uv run python minlplib/maximum_determinant/gamspy_model.py 7
```

Both fit the demo license.

There is no `instances.csv`, because an instance only has a size.

## Results

GAMSPy's default solver, CPLEX, proved that these solutions are optimal. A determinant is a whole number, so a gap below 1 is enough.

| Instance | Variables | Constraints | Determinant | Reference value | Type |
|---|---|---|---|---|---|
| `hadamard_4` | 64 | 143 | 3 | 3 [1] | Published |
| `hadamard_5` | 137 | 351 | 5 | 5 [1] | Published |
| `hadamard_7` | 625 | 1,919 | 32 | 32 [1] | Published |

For size 7, the best determinant is equal to Hadamard's bound, so the solver only has to find it. This takes longer than the other sizes, so the tests only check the bound and don't solve it. MINLPLib lists a much weaker bound of 721.

For size 6, the solver finds the best value of 9 quickly, but Hadamard's bound is 14, and the proof doesn't end in reasonable time. MINLPLib also has the sizes 8 and 9, with 56 and 144. The largest determinants of small sizes are known from theory [3].

## Source

- **Problem:** the description on [POLIP](https://polip.zib.de/hadamard/hadamard_4.php) [2]. An instance has no data except for its size.

References:

1. MINLPLib, instances [`hadamard_4`](https://www.minlplib.org/hadamard_4.html), [`hadamard_5`](https://www.minlplib.org/hadamard_5.html) and [`hadamard_7`](https://www.minlplib.org/hadamard_7.html).
2. [POLIP, Library for Polynomially Constrained Mixed-Integer Programming](https://polip.zib.de/).
3. The On-Line Encyclopedia of Integer Sequences, [A003432](https://oeis.org/A003432).
