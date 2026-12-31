# Trim loss minimization

A paper mill cuts large rolls of paper into narrower ones that customers have ordered. A pattern says which rolls are cut next to each other from a large roll. What is left over at the side is waste. Each new pattern costs time, because the knives have to be moved. Choose the patterns and how often each one is cut, so that all orders are met with few large rolls and few patterns.

These are the instances `tln2` to `tln12` of MINLPLib [1-6]. The problem is from a paper by Harjunkoski, Westerlund, Pörn and Skrifvars [7].

## Formulation

There are two formulations. The first one is the original one, and the second one is needed to solve the instances.

**Sets**

- $`i \in I`$: products
- $`j \in J`$: patterns, as many as there are products

**Parameters**

- $`b_i`$: width of a roll (`width` in the code)
- $`d_i`$: number of ordered rolls (`ordered`)
- $`B`$: width of a large roll (`raw_width`)
- $`\Delta`$: most waste of a large roll (`most_waste`)
- $`N`$: most rolls in a pattern, which depends on the number of knives (`most_rolls`)
- $`M`$: how often a pattern can be repeated (`most_repeats`)
- $`k_j = j / 10`$: cost of the $`j`$-th pattern (`setup_cost`)

### Find the patterns

**Variables**

- $`n_{ij} \in \{0, \ldots, N\}`$: rolls of product $`i`$ in pattern $`j`$ (`cut`)
- $`m_j \in \mathbb{Z}_{\ge 0}`$: large rolls that are cut with pattern $`j`$ (`repeats`)
- $`y_j \in \{0, 1\}`$: 1 if pattern $`j`$ is used (`use`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{j \in J} \left( m_j + k_j y_j \right) \\
\text{s.t.} \quad & \sum_{j \in J} m_j n_{ij} \ge d_i && \forall i \in I \\
& B - \Delta \le \sum_{i \in I} b_i n_{ij} \le B && \forall j \in J \\
& \sum_{i \in I} n_{ij} \le N && \forall j \in J \\
& m_j \le M y_j && \forall j \in J
\end{aligned}
```

A large roll costs 1. The first pattern costs 0.1, the second one 0.2, and so on. The constraints say, in order:

1. All orders are met.
2. A pattern fits on a large roll, and not too much is left over. As in the source, this also holds for patterns that aren't used, which changes nothing.
3. There are only a few knives.
4. Only used patterns are cut. The source also says that a used pattern is cut at least once. This isn't needed, because a pattern costs something.

The first constraint multiplies two variables, so the model is nonconvex. SBB, GAMSPy's default solver for it, only looks for local optima. For `tln4`, it stopped at a cost of 11.3 instead of 8.3, and for `tln7` it found nothing. A global solver such as BARON or SCIP is needed.

### Choose from all patterns

The widths leave only a few patterns: 34 for `tln4`, and 63 for `tln12`. The code lists them all. The set of these patterns is $`P`$, and $`a_{pi}`$ is the number of rolls of product $`i`$ in pattern $`p`$ (`rolls`).

**Variables**

- $`m_p \in \mathbb{Z}_{\ge 0}`$: large rolls that are cut with pattern $`p`$ (`repeats`)
- $`x_p \in \mathbb{Z}_{\ge 0}`$: how often pattern $`p`$ is set up (`choose`)
- $`y_j \in \{0, 1\}`$: 1 if there is a $`j`$-th setup (`use`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{p \in P} m_p + \sum_{j \in J} k_j y_j \\
\text{s.t.} \quad & \sum_{p \in P} a_{pi} m_p \ge d_i && \forall i \in I \\
& m_p \le M x_p && \forall p \in P \\
& \sum_{p \in P} x_p = \sum_{j \in J} y_j
\end{aligned}
```

The constraints say, in order:

1. All orders are met.
2. Only patterns that are set up are cut. In the first model, two of the patterns can be equal. A pattern can therefore be set up twice here, and then be repeated twice as often.
3. Each setup is counted. The cheapest ones are $`j = 1, 2, \ldots`$, so the solver chooses these first.

Both models have the same best cost, but this one is linear. A solver can prove that a solution is optimal.

## Run it

```bash
uv run python minlplib/trim_loss_minimization/gamspy_model.py        # tln4
uv run python minlplib/trim_loss_minimization/gamspy_model.py tln12
```

This solves the second model. All instances fit the demo license. They are so small that their numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

CPLEX, GAMSPy's default solver for the second model, proved that these costs are optimal:

| Instance | Products | Patterns | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `tln2` | 2 | 2 | 6 | 5 | 5.3 | 5.3 [1] | Published |
| `tln4` | 4 | 34 | 72 | 39 | 8.3 | 8.3 [2] | Published |
| `tln5` | 5 | 78 | 161 | 84 | 10.3 | 10.3 [3] | Published |
| `tln6` | 6 | 51 | 108 | 58 | 15.3 | 15.3 [4] | Published |
| `tln7` | 7 | 94 | 195 | 102 | 15.0 | 15.0 [5] | Published |
| `tln12` | 12 | 63 | 138 | 76 | 90.5 | 90.5 [6] | Published |

For `tln12`, MINLPLib lists 90.5 as the best known value but only a lower bound of 87.04. The second model shows that 90.5 is optimal.

The best solution of `tln4` has two patterns, and each one is cut four times:

- one roll of product 1, three of product 3 and one of product 4, without waste
- one roll of product 1, two of product 2 and two of product 4, with a waste of 20

The first model has 24 variables and 20 constraints for `tln4`. The pipeline solves it with BARON and SCIP.

## Source

- **Problem:** Harjunkoski, Westerlund, Pörn and Skrifvars [7]. We had no access to the paper, so the problem definition is the description and the constraints in MacMINLP.
- **Data:** the files [`trimlon2.dat`](https://www.mcs.anl.gov/~leyffer/MacMINLP/problems/trimlon2.dat) to [`trimlon12.dat`](https://www.mcs.anl.gov/~leyffer/MacMINLP/problems/trimlon12.dat) of [MacMINLP](https://www.mcs.anl.gov/~leyffer/MacMINLP/), a collection by Sven Leyffer. It states no license. Only the numbers are used here, and the models are written from the problem definition.

The model [`trimloss`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_trimloss.html) in the GAMS Model Library has the products of `tln6`, but it demands more large rolls and limits the repeats further. Its best known solution costs 16.3.

References:

1. MINLPLib, instance [`tln2`](https://www.minlplib.org/tln2.html).
2. MINLPLib, instance [`tln4`](https://www.minlplib.org/tln4.html).
3. MINLPLib, instance [`tln5`](https://www.minlplib.org/tln5.html).
4. MINLPLib, instance [`tln6`](https://www.minlplib.org/tln6.html).
5. MINLPLib, instance [`tln7`](https://www.minlplib.org/tln7.html).
6. MINLPLib, instance [`tln12`](https://www.minlplib.org/tln12.html).
7. I. Harjunkoski, T. Westerlund, R. Pörn and H. Skrifvars, "Different transformations for solving non-convex trim loss problems by MINLP", *European Journal of Operational Research* 105 (1998), pages 594-603.
