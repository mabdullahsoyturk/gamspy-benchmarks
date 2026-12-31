# Unconstrained guillotine cutting

Cut smaller rectangular pieces from one large plate, to get the highest total value. Each piece has a value, and you can cut as many of each as you like.

Every cut must be a guillotine cut. It goes in a straight line through the whole plate, parallel to a side, and gives two smaller plates. These can be cut again. Leftover material has no value, and pieces can't be rotated.

## Formulation

Each cut turns one plate into two smaller ones, and each plate can also become a piece. The model counts how often this happens for each plate size.

**Sets**

- $`i \in I`$: pieces
- $`p \in P`$: plate sizes
- $`k \in K`$: possible cuts. A cut is a plate size, a direction and a position.
- $`K_p \subseteq K`$: cuts that divide plate $`p`$ (`divides` in the code)
- $`F`$: pairs $`(p, i)`$ where piece $`i`$ fits on plate $`p`$ (`fits` in the code)

**Parameters**

- $`v_i`$: value of piece $`i`$ (`value` in the code)
- $`a_{kp}`$: number of plates $`p`$ that cut $`k`$ gives, which is 0, 1 or 2 (`parts` in the code)
- $`s_p`$: number of plates $`p`$ at the start, which is 1 for the stock plate and 0 for all others (`stock` in the code)

**Variables**

- $`x_k \in \{0, 1, 2, \dots\}`$: how often cut $`k`$ is made (`cut` in the code)
- $`y_{pi} \in \{0, 1, 2, \dots\}`$: number of plates $`p`$ that become a piece $`i`$ (`take` in the code)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{(p,i) \in F} v_i y_{pi} \\
\text{s.t.} \quad & \sum_{i : (p,i) \in F} y_{pi} + \sum_{k \in K_p} x_k \le s_p + \sum_{k \in K} a_{kp} x_k && \forall p \in P \\
& x_k \in \{0, 1, 2, \dots\} && \forall k \in K \\
& y_{pi} \in \{0, 1, 2, \dots\} && \forall (p,i) \in F
\end{aligned}
```

In the first constraint, the left side counts the plates of a size that are used, as a piece or for another cut. The right side counts the plates of that size that exist.

The plates and cuts come from [guillotine_cutting.py](../../common/guillotine_cutting.py). It leaves out cuts that are never needed, such as cuts past the middle of a plate, because the two parts can switch places. It also makes plates smaller if the rest is too narrow to be used.

## Run it

```bash
uv run python or_library/unconstrained_guillotine_cutting/gamspy_model.py           # gcut1
uv run python or_library/unconstrained_guillotine_cutting/gamspy_model.py gcut12    # needs a full license
```

The first one fits the demo license, and so do `gcut5`, `gcut6`, `gcut9` and `gcut10`.

[instances.csv](instances.csv) lists all 13 instances. `gcut13` is too large for this model: its plate is 3,000 by 3,000 and many pieces are small compared to the plate, so there are too many possible cuts.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality.

| Instance | Plate | Pieces | Variables | Constraints | Total value | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `gcut1` | 250 × 250 | 10 | 275 | 48 | 56,460 | 56,460 [1] | Published |
| `gcut2` | 250 × 250 | 20 | 4,280 | 398 | 60,536 | 60,536 [1] | Published |
| `gcut5` | 500 × 500 | 10 | 753 | 118 | 246,000 | 246,000 [1] | Published |
| `gcut6` | 500 × 500 | 20 | 1,847 | 237 | 238,998 | 238,998 [1] | Published |
| `gcut9` | 1,000 × 1,000 | 10 | 937 | 144 | 971,100 | 971,100 [1] | Published |
| `gcut12` | 1,000 × 1,000 | 50 | 37,664 | 1,887 | 979,986 | 979,986 [1] | Published |

## Source

- **Instances:** [OR-Library, unconstrained guillotine cutting](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/gcutinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** J. E. Beasley, ["Algorithms for Unconstrained Two-Dimensional Guillotine Cutting"](https://doi.org/10.1057/jors.1985.51), *Journal of the Operational Research Society* 36 (1985), 297–306.
- **Formulation:** adapted from F. Furini, E. Malaguti and D. Thomopulos, ["Modeling Two-Dimensional Guillotine Cutting Problems via Integer Programming"](https://doi.org/10.1287/ijoc.2016.0710), *INFORMS Journal on Computing* 28 (2016), 736–751.

References:

1. G. Cintra, [Unconstrained two-dimensional guillotine cutting](https://www.ime.usp.br/~glauber/gcut), optimal values for all 13 instances. The names that end in `r` are for pieces that can be rotated.
