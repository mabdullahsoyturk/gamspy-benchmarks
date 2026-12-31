# Fast matrix multiplication

The usual way to multiply two matrices with two rows and two columns needs eight multiplications of numbers. Strassen found a way with seven: each of them multiplies a sum of numbers of the first matrix with a sum of numbers of the second one, and the numbers of the result are sums of these products. Find such sums for a given number of multiplications, with as few terms as possible.

L. Sorber and M. Van Barel wrote this as a MIP, and L. Sorber submitted it to MIPLIB [1, 2].

## Formulation

The sums are in three matrices $`U`$, $`V`$ and $`W`$ with the entries −1, 0 and 1. Multiplication $`r`$ uses the first matrix with the signs in column $`r`$ of $`U`$, and the second one with the signs in column $`r`$ of $`V`$. Column $`r`$ of $`W`$ says in which numbers of the result the product is used.

**Sets**

- $`I`$: numbers in a matrix with $`n`$ rows and columns, so there are $`n^2`$. The result is counted by columns, and the other two matrices by rows.
- $`R`$: multiplications
- $`F = \{U, V, W\}`$: factor matrices
- $`G = \{-1, 1\}^3`$: signs of three numbers. $`G^+`$ are the ones with the product 1, and $`G^-`$ the ones with the product −1.

**Parameters**

- $`t_{ijk}`$: 1 if the product of number $`i`$ of the first matrix and number $`j`$ of the second one is a part of number $`k`$ of the result (`tensor` in the code)
- $`P`$: penalty for an error. It is a power of 10, and it is at least the number of entries of the three factors.

**Variables**

- $`u^+_{ir}, u^-_{ir} \in \{0, 1\}`$: 1 if $`U`$ has a 1 or a −1 here (`plus`, `minus`)
- $`y_{ijkr}`$: product of three entries, one of each factor (`value`)
- $`e_{ijk} \ge 0`$: error (`error`)

**The same numbers in all factors**

The three factors have the same columns in another order. The columns of $`U`$ are in four groups, and $`U = [A\ B\ C\ D]`$, $`V = [A\ D\ B\ C]`$, $`W = [A\ C\ D\ B]`$. There are $`s`$ columns in $`A`$ and $`t`$ columns in each other group, so there are $`s + 3t`$ multiplications. This makes the model smaller, but it leaves out solutions that don't have this form.

So $`V`$ and $`W`$ need no variables. With $`c(f, r)`$ as the column of $`U`$ that is column $`r`$ of factor $`f`$ (`same`), and with $`h_U = i`$, $`h_V = j`$, $`h_W = k`$ (`part`), let

```math
a_f = u^+_{h_f, c(f,r)} - u^-_{h_f, c(f,r)}, \qquad
b_f = u^+_{h_f, c(f,r)} + u^-_{h_f, c(f,r)}
```

be the entry of factor $`f`$ for $`i, j, k, r`$ and its absolute value.

**Model**

```math
\begin{aligned}
\min \quad & P \sum_{i,j,k \in I} e_{ijk} + 3 \sum_{i \in I} \sum_{r \in R} (u^+_{ir} + u^-_{ir}) \\
\text{s.t.} \quad & u^+_{ir} + u^-_{ir} \le 1 && \forall i, r \\
& -b_f \le y_{ijkr} \le b_f && \forall f, i, j, k, r \\
& y_{ijkr} \ge \sum_{f \in F} g_f a_f - 2 && \forall i, j, k, r,\ g \in G^+ \\
& y_{ijkr} \le 2 - \sum_{f \in F} g_f a_f && \forall i, j, k, r,\ g \in G^- \\
& -e_{ijk} \le \sum_{r \in R} y_{ijkr} - t_{ijk} \le e_{ijk} && \forall i, j, k \\
& \sum_{i \in I} (u^+_{ir} + u^-_{ir}) \ge 1 && \forall r \\
& \sum_{r \in R} (u^+_{ir} + u^-_{ir}) \ge 1 && \forall i \\
& 3 \sum_{i \in I} \sum_{r \in R} (u^+_{ir} + u^-_{ir}) \ge 3 n^3 + 1
\end{aligned}
```

The constraints say, in order:

1. An entry is −1, 0 or 1.
2. The product is 0 if one of the entries is 0.
3. The product is 1 if the entries have signs with the product 1. The sum is 3 if the signs are exactly $`g`$, and at most 2 otherwise.
4. The product is −1 if the entries have signs with the product −1.
5. The error is the distance between the sum of the products and the exact value.
6. No column is zero.
7. No row is zero.
8. The factors have enough entries that aren't zero.

The last three constraints are from the model of Sorber and Van Barel, to help the solver. The last one is only for solutions without errors that have fewer than $`n^3`$ multiplications. If there is no such solution, it can change the best value: with six multiplications, the best value is 230 with it, and 218 without it.

Their model also limits each error to 1. This doesn't change the results here.

## Run it

```bash
uv run python miplib/fast_matrix_multiplication/gamspy_model.py                      # fastxgemm-n2r7s4t1
uv run python miplib/fast_matrix_multiplication/gamspy_model.py fastxgemm-n2r6s0t2
```

The program prints the sums. The instances are too large for the demo license.

## Results

CPLEX proved both results.

| Instance | $`n`$ | $`s`$ | $`t`$ | Multiplications | Variables | Constraints | Objective value | Reference value | Type |
|---|---|---|---|---|---|---|---|---|---|
| `fastxgemm-n2r7s4t1` | 2 | 4 | 1 | 7 | 568 | 6,440 | 42 | 42 [1] | Published |
| `fastxgemm-n2r6s0t2` | 2 | 0 | 2 | 6 | 496 | 5,539 | 230 | 230 [1] | Published |

With seven multiplications, there are no errors, and the three factors have 42 entries that aren't zero. With six, there are two errors, and each one costs 100. Six multiplications are never enough, also without the special form of the factors. The proofs are cited in [2].

## Source

- **Problem:** the paper of Sorber and Van Barel [2]. An instance only has three numbers, and they are in [data_loader.py](data_loader.py). So there is no data with a license, and no `instances.csv`.

References:

1. MIPLIB 2017, instances [`fastxgemm-n2r7s4t1`](https://miplib.zib.de/instance_details_fastxgemm-n2r7s4t1.html) and [`fastxgemm-n2r6s0t2`](https://miplib.zib.de/instance_details_fastxgemm-n2r6s0t2.html).
2. L. Sorber and M. Van Barel, "A mixed-integer linear program formulation for fast matrix multiplication", 2017. It is in the [collection of models](https://miplib.zib.de/download.html) of MIPLIB 2017.
