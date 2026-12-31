# Multidimensional knapsack

Choose items to get the highest total profit. Each item takes an amount of several limited resources, such as weight, volume and money. The chosen items must fit within all of them. With only one resource, this is the classic knapsack problem.

## Formulation

**Sets**

- $`i \in I`$: limited resources
- $`j \in J`$: items

**Parameters**

- $`p_j`$: profit of item $`j`$ (`profit` in the code)
- $`b_i`$: available amount of resource $`i`$ (`capacity` in the code)
- $`r_{ij}`$: amount of resource $`i`$ that item $`j`$ takes (`usage` in the code)

**Variables**

- $`x_j \in \{0, 1\}`$: 1 if item $`j`$ is chosen (`choose` in the code)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{j \in J} p_j x_j \\
\text{s.t.} \quad & \sum_{j \in J} r_{ij} x_j \le b_i && \forall i \in I \\
& x_j \in \{0, 1\} && \forall j \in J
\end{aligned}
```

## Run it

```bash
uv run python or_library/multidimensional_knapsack/gamspy_model.py                  # mknap1-7
uv run python or_library/multidimensional_knapsack/gamspy_model.py mknap2-WEING1
```

Both fit the demo license, and so do all other problems here.

Each file contains several problems. [instances.csv](instances.csv) lists the 11 files, with 325 problems in total:

- `mknap1` has 7 problems with up to 50 items: `mknap1-1` to `mknap1-7`.
- `mknap2` has 48 problems from the literature. They have names, such as `mknap2-WEING1` and `mknap2-SENTO1`.
- `mknapcb1` to `mknapcb9` have 30 problems each, with 100, 250 or 500 items and 5, 10 or 30 resources. They get harder with more items and more resources, and many of them take a long time to solve to proven optimality.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality.

| Problem | Items | Resources | Variables | Constraints | Total profit | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `mknap1-1` | 6 | 10 | 6 | 10 | 3,800 | 3,800 [1] | Published |
| `mknap1-2` | 10 | 10 | 10 | 10 | 8,706.1 | 8,706.1 [1] | Published |
| `mknap1-3` | 15 | 10 | 15 | 10 | 4,015 | 4,015 [1] | Published |
| `mknap1-4` | 20 | 10 | 20 | 10 | 6,120 | 6,120 [1] | Published |
| `mknap1-5` | 28 | 10 | 28 | 10 | 12,400 | 12,400 [1] | Published |
| `mknap1-6` | 39 | 5 | 39 | 5 | 10,618 | 10,618 [1] | Published |
| `mknap1-7` | 50 | 5 | 50 | 5 | 16,537 | 16,537 [1] | Published |
| `mknap2-WEING1` | 28 | 2 | 28 | 2 | 141,278 | 141,278 [2] | Published |
| `mknap2-SENTO1` | 60 | 30 | 60 | 30 | 7,772 | 7,772 [2] | Published |
| `mknap2-PB7` | 37 | 30 | 37 | 30 | 1,035 | 1,035 [2] | Published |
| `mknapcb1-1` | 100 | 5 | 100 | 5 | 24,381 | 24,381 [3] | Published |
| `mknapcb1-11` | 100 | 5 | 100 | 5 | 42,757 | 42,757 [3] | Published |

For the `mknapcb` problems, OR-Library lists the best values that a genetic algorithm found. They aren't always optimal, but the two in this table are.

## Source

- **Instances:** [OR-Library, multidimensional knapsack problem](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/mknapinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin of `mknap1`:** C. C. Petersen, ["Computational Experience with Variants of the Balas Algorithm Applied to the Selection of R&D Projects"](https://doi.org/10.1287/mnsc.13.9.736), *Management Science* 13 (1967), 736–750.
- **Origin of `mknap2`:** several papers, listed at the start of the [file](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/mknap2.txt).
- **Origin of `mknapcb1` to `mknapcb9`:** P. C. Chu and J. E. Beasley, ["A Genetic Algorithm for the Multidimensional Knapsack Problem"](https://doi.org/10.1023/A:1009642405419), *Journal of Heuristics* 4 (1998), 63–86.

References:

1. OR-Library, [mknap1.txt](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/mknap1.txt), which contains the optimal value of each problem.
2. OR-Library, [mknap2.txt](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/mknap2.txt), which contains the optimal value of each problem.
3. OR-Library, [best values for mknapcb1 to mknapcb9](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/mkcbres.txt). The problem `mknapcb1-1` is called `5.100-00` there.
