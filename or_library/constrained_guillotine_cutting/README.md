# Constrained guillotine cutting

Cut smaller rectangular pieces from one large plate, to get the highest total value. Each piece has a value, and only a limited number of each can be cut.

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
- $`l_i`$: how many pieces $`i`$ can be cut at most (`limit` in the code)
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
& \sum_{p : (p,i) \in F} y_{pi} \le l_i && \forall i \in I \\
& x_k \in \{0, 1, 2, \dots\} && \forall k \in K \\
& y_{pi} \in \{0, 1, 2, \dots\} && \forall (p,i) \in F
\end{aligned}
```

In the first constraint, the left side counts the plates of a size that are used, as a piece or for another cut. The right side counts the plates of that size that exist. The second limits the number of each piece.

The plates and cuts come from [guillotine_cutting.py](../../common/guillotine_cutting.py). It leaves out cuts that are never needed, such as cuts past the middle of a plate, because the two parts can switch places. It also makes plates smaller if the rest is too narrow to be used.

## Run it

```bash
uv run python or_library/constrained_guillotine_cutting/gamspy_model.py           # cgcut1
uv run python or_library/constrained_guillotine_cutting/gamspy_model.py cgcut2    # needs a full license
```

The first one fits the demo license. [instances.csv](instances.csv) lists all three instances.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance to proven optimality.

| Instance | Plate | Pieces | Variables | Constraints | Total value | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `cgcut1` | 15 × 10 | 7 | 1,263 | 137 | 244 | 244 [1] | Published |
| `cgcut2` | 40 × 70 | 10 | 11,233 | 750 | 2,892 | 2,892 [1] | Published |
| `cgcut3` | 40 × 70 | 20 | 6,142 | 525 | 1,860 | 1,860 [1] | Published |

## Source

- **Instances:** [OR-Library, constrained guillotine cutting](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/cgcutinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** N. Christofides and C. Whitlock, ["An Algorithm for Two-Dimensional Cutting Problems"](https://doi.org/10.1287/opre.25.1.30), *Operations Research* 25 (1977), 30–44.
- **Formulation:** adapted from F. Furini, E. Malaguti and D. Thomopulos, ["Modeling Two-Dimensional Guillotine Cutting Problems via Integer Programming"](https://doi.org/10.1287/ijoc.2016.0710), *INFORMS Journal on Computing* 28 (2016), 736–751.

References:

1. PackLib², [results of Christofides and Whitlock](https://www.ibr.cs.tu-bs.de/alg/packlib/article/cw-atdcp-77.shtml), which lists the optimal value of each instance.
