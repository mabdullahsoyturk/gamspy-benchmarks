# Unequal rectangles

Pack rectangles of different sizes into a circle, so that the packed area is as large as possible. Not all rectangles fit, so the model also chooses which ones to pack. The rectangles can't overlap or be rotated, and their sides are parallel to the axes.

The paper behind these instances also maximizes the number of packed rectangles. This model only maximizes the area.

## Formulation

The center of the circle is at $`(0, 0)`$. Rectangles that are larger than the circle are left out before the model is built.

**Sets**

- $`i, j \in I`$: rectangles

**Parameters**

- $`R`$: radius of the circle
- $`l_i`$, $`w_i`$: length and width of rectangle $`i`$
- $`\bar{x}_i = \sqrt{R^2 - (w_i / 2)^2} - l_i / 2`$: largest $`x`$ of the center of rectangle $`i`$ (`max_x` in the code)
- $`\bar{y}_i = \sqrt{R^2 - (l_i / 2)^2} - w_i / 2`$: largest $`y`$ of the center of rectangle $`i`$ (`max_y` in the code)

**Variables**

- $`p_i \in \{0, 1\}`$: 1 if rectangle $`i`$ is packed (`pack` in the code)
- $`x_i \in [-\bar{x}_i, \bar{x}_i]`$, $`y_i \in [-\bar{y}_i, \bar{y}_i]`$: center of rectangle $`i`$
- $`u_i, v_i \ge 0`$: how far rectangle $`i`$ goes from the center of the circle, along each axis (`far_x` and `far_y` in the code)
- $`a_{ij} \in \{0, 1\}`$: 1 if rectangle $`i`$ must be to the left of rectangle $`j`$ (`left_of` in the code)
- $`b_{ij} \in \{0, 1\}`$: 1 if rectangle $`i`$ must be below rectangle $`j`$ (`below` in the code)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{i \in I} l_i w_i p_i \\
\text{s.t.} \quad & u_i \ge x_i + \tfrac{l_i}{2} p_i, \quad u_i \ge -x_i + \tfrac{l_i}{2} p_i && \forall i \in I \\
& v_i \ge y_i + \tfrac{w_i}{2} p_i, \quad v_i \ge -y_i + \tfrac{w_i}{2} p_i && \forall i \in I \\
& u_i^2 + v_i^2 \le R^2 && \forall i \in I \\
& a_{ij} + a_{ji} + b_{ij} + b_{ji} \ge p_i + p_j - 1 && \forall i < j \\
& x_i + \tfrac{l_i}{2} \le x_j - \tfrac{l_j}{2} + \left(\bar{x}_i + \tfrac{l_i}{2} + \bar{x}_j + \tfrac{l_j}{2}\right) (1 - a_{ij}) && \forall i \ne j \\
& y_i + \tfrac{w_i}{2} \le y_j - \tfrac{w_j}{2} + \left(\bar{y}_i + \tfrac{w_i}{2} + \bar{y}_j + \tfrac{w_j}{2}\right) (1 - b_{ij}) && \forall i \ne j \\
& \sum_{i \in I} l_i w_i p_i \le \pi R^2 \\
& p_i, a_{ij}, b_{ij} \in \{0, 1\}
\end{aligned}
```

The first three constraints keep each packed rectangle in the circle: $`(u_i, v_i)`$ is at least as far from the center as the farthest corner. The next three prevent overlaps. If two rectangles are packed, one of them must be to the left of or below the other. The last constraint says that the packed area can't be larger than the circle. It isn't needed for a correct solution, but it helps the solver.

Without the binary restrictions, all of this is convex. So CPLEX can prove that a solution is optimal.

## Run it

```bash
uv run python or_library/unequal_rectangles/gamspy_model.py              # rect1-3
uv run python or_library/unequal_rectangles/gamspy_model.py square1-1
```

Both fit the demo license.

[instances.csv](instances.csv) lists six files. `rect1`, `rect2` and `rect3` have 10, 20 and 30 rectangles, and `square1`, `square2` and `square3` have as many squares. Each file has three radii, so there are 18 problems: `rect1-2` is `rect1` with the second radius.

The model uses CPLEX. GAMSPy's default solver for this kind of model, SBB, is much slower here.

## Results

CPLEX solved every problem below to proven optimality. No optimal values are published. The last column shows the best area that the heuristic of López and Beasley found [1].

| Problem | Radius | Rectangles | Variables | Constraints | Area | Reference value | Type | Area in [1] |
|---|---|---|---|---|---|---|---|---|
| `rect1-1` | 2.95 | 10 | 189 | 226 | 18.4441 | 18.4441 | Proven | 18.4441 |
| `rect1-2` | 3.62 | 10 | 230 | 276 | 28.9390 | 28.9390 | Proven | 28.9390 |
| `rect1-3` | 4.18 | 10 | 230 | 276 | 39.4588 | 39.4588 | Proven | 37.6878 |
| `square1-1` | 3.44 | 10 | 230 | 276 | 23.9878 | 23.9878 | Proven | 22.9485 |
| `square1-2` | 4.21 | 10 | 230 | 276 | 37.7471 | 37.7471 | Proven | 36.7126 |
| `square1-3` | 4.87 | 10 | 230 | 276 | 52.7555 | 52.7555 | Proven | 51.7583 |

Larger problems are much harder. For `rect2-1`, with 20 rectangles, CPLEX stopped at a 30-minute limit with an area of 45.9961 and an upper bound of 46.7112. That is a gap of 1.6%. The heuristic in [1] found 43.3885.

## Source

- **Instances:** [OR-Library, packing unequal rectangles and squares](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/rspackinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** López and Beasley [1].
- **Formulation:** adapted from the same paper. Their model multiplies variables to prevent overlaps. This one uses binary variables for the four directions instead.

References:

1. C. O. López and J. E. Beasley, ["Packing Unequal Rectangles and Squares in a Fixed Size Circular Container Using Formulation Space Search"](https://doi.org/10.1016/j.cor.2018.02.012), *Computers & Operations Research* 94 (2018), 106–117. [Preprint](https://arxiv.org/abs/1802.07519), tables 2 and 3.
