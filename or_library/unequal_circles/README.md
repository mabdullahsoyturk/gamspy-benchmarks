# Unequal circles

Choose circles from a list and pack them into a circular container. They can't overlap or stick out. Pack as much area as possible.

The paper that introduced these problems also packs as many circles as possible. We only model the version with the area.

## Formulation

The center of the container is at $`(0, 0)`$.

**Sets**

- $`i, j \in I`$: circles, without those that are larger than the container

**Parameters**

- $`r_i`$: radius of circle $`i`$ (`radius` in the code)
- $`R`$: radius of the container (`size` in the code)

**Variables**

- $`p_i \in \{0, 1\}`$: 1 if circle $`i`$ is packed (`pack` in the code)
- $`(x_i, y_i)`$: center of circle $`i`$. The code also limits both to $`\pm (R - r_i)`$, which follows from the first constraint.

**Model**

```math
\begin{aligned}
\max \quad & \sum_{i \in I} \pi r_i^2 p_i \\
\text{s.t.} \quad & x_i^2 + y_i^2 \le (R - r_i)^2 && \forall i \in I \\
& (x_i - x_j)^2 + (y_i - y_j)^2 \ge (r_i + r_j)^2 (p_i + p_j - 1) && \forall i < j \\
& p_i + p_j \le 1 && \forall i < j,\ r_i + r_j > R \\
& \sum_{i \in I} \pi r_i^2 p_i \le \pi R^2 \\
& p_i \in \{0, 1\}
\end{aligned}
```

The first constraint keeps each circle in the container. The second one keeps the centers of two packed circles far enough from each other. If one of the two isn't packed, the right side is 0 or less, so the constraint has no effect.

The last two constraints aren't needed for a correct solution, but they help the solver. Two circles that are too large together can't both be packed, and the packed area can't be larger than the container.

The second constraint isn't convex. A solver such as SBB can find good packings, but can't prove that they are optimal. *Global* solvers such as BARON and SCIP can.

## Run it

```bash
uv run python or_library/unequal_circles/gamspy_model.py                   # circle1-1, with SBB
uv run python or_library/unequal_circles/gamspy_model.py circle1-3
uv run python or_library/unequal_circles/gamspy_model.py circle1-1 BARON   # needs a license for BARON
```

With SBB, the problems of `circle1` fit the demo license.

[instances.csv](instances.csv) lists four files with 10, 20, 30 and 40 circles. Each file has three container radii, so there are 12 problems: `circle1-2` is `circle1` with the second radius.

## Results

BARON and SCIP both solved these problems to proven optimality. The reference values are the best ones that López and Beasley found, as listed in [1, Table 1].

| Problem | Container radius | Circles | Variables | Constraints | Area | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `circle1-1` | 6.58 | 10 | 30 | 78 | 83.0804 | 83.080 [1] | Published |
| `circle1-2` | 8.06 | 10 | 30 | 71 | 124.6201 | 124.620 [1] | Published |

The third radius is harder. For `circle1-3`, with radius 9.31, BARON stopped at a 30-minute limit with an area of 188.39 and an upper bound of 271.81. That is a gap of 31% of the upper bound. This model has 30 variables and 56 constraints. López and Beasley found a packing with an area of 197.071 [1, Table 1].

## Source

- **Instances:** [OR-Library, packing unequal circles](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/circleinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** C. O. López and J. E. Beasley, ["A formulation space search heuristic for packing unequal circles in a fixed size circular container"](https://doi.org/10.1016/j.ejor.2015.10.062), *European Journal of Operational Research* 251(1) (2016), 64–73.
- **Formulation:** adapted from the same paper, as described in [1].

References:

1. S. Masuda, T. Okuno and Y. Ikebe, ["Algorithms for the circle packing problem based on mixed-integer DC programming"](https://www.kurims.kyoto-u.ac.jp/~kyodo/kokyuroku/contents/pdf/2108-06.pdf), *RIMS Kôkyûroku* 2108, 50–69. They write 10-1 for our `circle1-1`.
