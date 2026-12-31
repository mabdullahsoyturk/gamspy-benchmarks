# Unconstrained binary quadratic programming

Choose any number of items. Each item has a value of its own, and each pair of items has an extra value that counts only if you choose both. Values can be negative. Pick the items with the highest total value.

There are no constraints at all, but the problem is hard, because each choice changes what the other items are worth.

## Formulation

**Sets**

- $`i, j \in I`$: items

**Parameters**

- $`q_{ij}`$: value of choosing both item $`i`$ and item $`j`$ (`value` in the code). The matrix is symmetric, so the value of a pair counts twice: once as $`q_{ij}`$ and once as $`q_{ji}`$. The value of item $`i`$ itself is $`q_{ii}`$.

**Variables**

- $`x_i \in \{0, 1\}`$: 1 if item $`i`$ is chosen (`choose` in the code)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{i \in I} \sum_{j \in I} q_{ij} x_i x_j \\
\text{s.t.} \quad & x_i \in \{0, 1\} && \forall i \in I
\end{aligned}
```

## Run it

```bash
uv run python or_library/unconstrained_binary_quadratic_programming/gamspy_model.py             # bqp50-1
uv run python or_library/unconstrained_binary_quadratic_programming/gamspy_model.py bqp100-1
```

Both fit the demo license.

Each file contains several problems: `bqp50-1` is the first problem in the file `bqp50`. [instances.csv](instances.csv) lists the seven files, with 105 problems in total. The number in a name such as `bqp50` is the number of items.

The 45 problems in `bqpgka` have between 20 and 500 items. In the literature, they have names such as `gka8a`, for the eighth problem in group a. The groups follow each other in the file: problems 1 to 8 are group a, 9 to 18 group b, 19 to 25 group c, 26 to 35 group d, 36 to 40 group e and 41 to 45 group f.

With up to 100 items, CPLEX solves the problems easily if only about 10% of the pairs have a value. With 250 items, or with 100 items and a value for every pair, proving the optimum takes much longer.

## Results

GAMSPy's default solver for this type of model, SBB, only finds local optima here. The model therefore uses CPLEX, which solved every problem below to proven optimality.

| Problem | Items | Variables | Constraints | Total value | Reference value | Type |
|---|---|---|---|---|---|---|
| `bqp50-1` | 50 | 50 | 0 | 2,098 | 2,098 [1] | Published |
| `bqp50-2` | 50 | 50 | 0 | 3,702 | 3,702 [1] | Published |
| `bqp50-3` | 50 | 50 | 0 | 4,626 | 4,626 [1] | Published |
| `bqp100-1` | 100 | 100 | 0 | 7,970 | 7,970 [1] | Published |
| `bqp100-2` | 100 | 100 | 0 | 11,036 | 11,036 [1] | Published |
| `bqpgka-8` (`gka8a`) | 100 | 100 | 0 | 11,109 | 11,109 [1] | Published |
| `bqpgka-19` (`gka1c`) | 40 | 40 | 0 | 5,058 | 5,058 [1] | Published |

In `bqp50-2`, one item has no values, so GAMSPy leaves it out and passes 49 variables to the solver.

## Source

- **Instances:** [OR-Library, unconstrained binary quadratic programming](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/bqpinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin of the `bqp` files with a number:** J. E. Beasley, ["Heuristic Algorithms for the Unconstrained Binary Quadratic Programming Problem"](https://people.brunel.ac.uk/~mastjjb/jeb/bqp.pdf), working paper, Imperial College (1998).
- **Origin of `bqpgka`:** F. Glover, G. A. Kochenberger and B. Alidaee, ["Adaptive Memory Tabu Search for Binary Quadratic Programs"](https://doi.org/10.1287/mnsc.44.3.336), *Management Science* 44 (1998), 336–345.

References:

1. A. Wiegele, ["Biq Mac Library – A collection of Max-Cut and quadratic 0-1 programming instances of medium size"](https://biqmac.aau.at/biqmaclib.pdf) (2007), tables 1 and 2. The library minimizes, so its values have the opposite sign.
