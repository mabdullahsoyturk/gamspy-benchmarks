# Two-coloring of Pythagorean triples

Three positive integers with $`a^2 + b^2 = c^2`$ are a Pythagorean triple, such as 3, 4 and 5. Color the numbers from 1 to $`n`$ red or blue so that no triple has only one color.

This is possible for all $`n`$ up to 7,824, and impossible from 7,825 on. Heule, Kullmann and Marek proved this in 2016 with a very large computation [2]. F. J. L. Willamowski submitted the two sizes 7,824 and 7,825 to MIPLIB [1].

## Formulation

**Sets**

- $`T`$: triples
- $`I_t`$: the three numbers of triple $`t`$ (`has` in the code)
- $`I`$: all numbers in these triples

**Variables**

- $`x_i \in \{0, 1\}`$: 1 if the number is red, 0 if it is blue (`red`)

**Model**

```math
\begin{aligned}
& \sum_{i \in I_t} x_i \ge 1 && \forall t \in T \\
& \sum_{i \in I_t} x_i \le 2 && \forall t \in T
\end{aligned}
```

The constraints say that at least one number of a triple is red, and at least one is blue. There is no objective, because every coloring is good.

**Fewer triples**

If a number is only in one triple, it can always get another color than one of the other two numbers. So the loader removes this triple. Then other numbers are in only one triple, so it repeats this until nothing changes. After the solve, these numbers get their colors in the opposite order.

## Run it

```bash
uv run python miplib/pythagorean_triples/gamspy_model.py        # numbers up to 1,000
uv run python miplib/pythagorean_triples/gamspy_model.py 3000
```

The default size fits the demo license.

## Results

| Numbers | Triples | Triples in the model | Variables | Constraints | Coloring | Reference value | Type |
|---|---|---|---|---|---|---|---|
| 1,000 | 881 | 578 | 415 | 1,156 | found | exists [2] | Published |
| 3,000 | 3,172 | 2,288 | 1,334 | 4,576 | found | exists [2] | Published |
| 5,000 | 5,681 | 4,233 | 2,289 | 8,466 | found | exists [2] | Published |
| 7,824 (`pythago7824`) | 9,465 | 7,326 | 3,740 | 14,652 | not found | exists [1, 2] | Published |

The model for 7,824 has the same size as the one in MIPLIB. CPLEX found no coloring for it within a time limit of 1,700 seconds, although there is one: MIPLIB has a solution.

## Source

- **Problem:** Heule, Kullmann and Marek [2]. The code computes the triples, so there is no `instances.csv`.

References:

1. MIPLIB 2017, instances [`pythago7824`](https://miplib.zib.de/instance_details_pythago7824.html) and [`pythago7825`](https://miplib.zib.de/instance_details_pythago7825.html).
2. M. J. H. Heule, O. Kullmann, and V. W. Marek, "Solving and Verifying the Boolean Pythagorean Triples Problem via Cube-and-Conquer", *Theory and Applications of Satisfiability Testing (SAT 2016)*, Lecture Notes in Computer Science, vol. 9710, pp. 228-245, 2016.
