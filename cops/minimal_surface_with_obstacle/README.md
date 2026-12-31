# Minimal surface with obstacle

Dip a wire frame into soap water, and the soap film takes the shape with the smallest area. Here, a block stands inside the frame, and the film is stretched over it. Find the surface with the smallest area that is not below the block.

This is problem 17 of the COPS collection [1].

## Continuous problem

The surface is given by its height $`v(x, y)`$ above each point of the square $`D = [0, 1] \times [0, 1]`$. On the sides with $`y = 0`$ and $`y = 1`$, the frame has the height $`1 - (2x - 1)^2`$. On the other two sides, its height is 0. The block has the height 1 and stands on the points with $`|x - \frac12| \le \frac14`$ and $`|y - \frac12| \le \frac14`$.

```math
\min \int_D \sqrt{1 + \lVert \nabla v \rVert^2} \quad \text{s.t. } v \text{ meets the frame, and } v \ge 1 \text{ over the block, } v \ge 0 \text{ elsewhere}
```

## Formulation

A grid divides the square into small rectangles, and each rectangle into two triangles. The surface is flat above each triangle, so the variables are its heights at the grid points.

**Sets**

- $`i \in \{0, \dots, n + 1\}`$, $`j \in \{0, \dots, m + 1\}`$: grid points across and up. The first and last ones are on the frame.

**Parameters**

- $`w = 1 / (n + 1)`$, $`h = 1 / (m + 1)`$: width and height of a small rectangle (`width` and `height` in the code)
- $`f_i = 1 - (2 i w - 1)^2`$: height of the frame at both ends (`frame` in the code)
- $`o_{ij}`$: height of the obstacle, 1 at the points of the block and 0 at the others (`obstacle` in the code). If the block ends between two grid points, the point outside of it also counts. Otherwise, the surface would cut through the edge of the block. The COPS model does the same.

**Variables**

- $`v_{ij} \ge o_{ij}`$: height of the surface at point $`(i, j)`$ (`surface` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \frac{w h}{2} \sum_{i=0}^{n} \sum_{j=0}^{m} \left( \sqrt{1 + \left( \frac{v_{i+1,j} - v_{ij}}{w} \right)^2 + \left( \frac{v_{i,j+1} - v_{ij}}{h} \right)^2} \right. \\
& \qquad \qquad \quad \left. {} + \sqrt{1 + \left( \frac{v_{i,j+1} - v_{i+1,j+1}}{w} \right)^2 + \left( \frac{v_{i+1,j} - v_{i+1,j+1}}{h} \right)^2} \right) \\
\text{s.t.} \quad & v_{i0} = v_{i,m+1} = f_i && \forall i \\
& v_{0j} = v_{n+1,j} = 0 && \forall j
\end{aligned}
```

The two square roots belong to the two triangles of a small rectangle. In the code, the heights on the frame are fixed variables, so the model has no constraints.

The model is nonlinear but convex, so a local optimum is also a global one. As in the report, the solver starts from the height $`f_i`$ at every point.

## Run it

```bash
uv run python cops/minimal_surface_with_obstacle/gamspy_model.py          # 25 x 25 points inside
uv run python cops/minimal_surface_with_obstacle/gamspy_model.py 50 100
```

The first one fits the demo license, and the second one needs a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`. The frame and the block are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found the optimum for every size below. It reports local optima, but they are global ones because the model is convex.

| Points inside | Variables | Constraints | Area | Reference value | Type |
|---|---|---|---|---|---|
| 25 x 25 | 729 | 0 | 2.52889 | 2.52889 | Proven |
| 50 x 50 | 2,704 | 0 | 2.51489 | 2.51488 [1] | Published |
| 50 x 75 | 4,004 | 0 | 2.50569 | 2.50568 [1] | Published |
| 50 x 100 | 5,304 | 0 | 2.50695 | 2.50694 [1] | Published |

The variables include the points on the frame. The report has no result for the first size. There, the test checks that moving any single point makes the area larger. The problem is convex and smooth, and each height only has its own lower bound, so no other surface can be better then.

## Source

- **Problem and data:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 17 and Table 17.2.
