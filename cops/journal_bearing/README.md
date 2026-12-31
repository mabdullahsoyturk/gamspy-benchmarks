# Journal bearing

A shaft turns inside a slightly larger tube, the bearing, and oil fills the gap between them. The shaft is not exactly in the middle, so the gap is narrow on one side. Find the pressure in the oil.

This is problem 16 of the COPS collection [1]. It is also part of the MINPACK-2 collection and of CUTEst [2].

## Continuous problem

The film of oil is unrolled into a rectangle $`D`$. The first coordinate $`x`$ is the angle around the shaft, from 0 to $`2 \pi`$, and the second one is the place along the shaft, from 0 to 20. The pressure $`p`$ is 0 at the boundary and can't be negative. Among all such functions, find the one with the lowest energy:

```math
\min \int_D \left( \tfrac12 (1 + \varepsilon \cos x)^3\, \lVert \nabla p \rVert^2 - \varepsilon \sin(x)\, p \right) \quad \text{s.t. } p \ge 0
```

The *eccentricity* $`\varepsilon = 0.1`$ tells how far the shaft is from the middle.

## Formulation

A grid divides the rectangle into small ones, and each of these into two triangles. The pressure is linear on each triangle, so the variables are its values at the grid points.

**Sets**

- $`i \in \{0, \dots, n + 1\}`$, $`j \in \{0, \dots, m + 1\}`$: grid points around the shaft and along it. The first and last ones are on the boundary.

**Parameters**

- $`w = 2 \pi / (n + 1)`$, $`h = 20 / (m + 1)`$: width and height of a small rectangle (`width` and `height` in the code)
- $`s_i = \varepsilon \sin(i w)`$: push of the shaft (`push` in the code)
- $`q_i = (1 + \varepsilon \cos(i w))^3`$: cube of the thickness of the film (`thickness` in the data loader)
- $`a_i = \frac12 (q_i + q_{i+1})`$: weight of the slope from $`i`$ to $`i + 1`$ (`weight_around` in the code)
- $`b_i = \frac16 (q_{i-1} + 4 q_i + q_{i+1})`$: weight of the slopes along the shaft at $`i`$ (`weight_along` in the code)

**Variables**

- $`p_{ij} \ge 0`$: pressure at point $`(i, j)`$, fixed to 0 on the boundary (`pressure` in the code)

**Model**

```math
\min \ w h \left( \frac12 \sum_{i \le n} \sum_{j} a_i \left( \frac{p_{i+1,j} - p_{ij}}{w} \right)^2 + \frac12 \sum_{i} \sum_{j \le m} b_i \left( \frac{p_{i,j+1} - p_{ij}}{h} \right)^2 - \sum_{i,j} s_i\, p_{ij} \right)
```

There are no constraints other than the bounds of the variables.

**Where the weights come from:** the energy of a triangle has the squared slopes along its two short sides, multiplied by the average of $`q`$ at its three corners. Each line between two neighboring points inside the grid belongs to two triangles, and its weight is the average of both. On the boundary, the slopes are 0. So the sum over all triangles is the same as this shorter sum over all lines. The test checks it.

The model is quadratic and convex, so a local optimum is also a global one. As in the report, the solver starts from a pressure that is proportional to $`\max(\sin x, 0)`$.

## Run it

```bash
uv run python cops/journal_bearing/gamspy_model.py          # 21 x 21 points inside
uv run python cops/journal_bearing/gamspy_model.py 98 98
```

The first one fits the demo license, and the second one needs a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, found the optimum for every size below. It reports local optima, but they are global ones because the model is convex.

| Points inside | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| 21 x 21 | 529 | 0 | -0.180046 | -0.18005 [2] | Published |
| 73 x 73 | 5,625 | 0 | -0.180548 | -0.18055 [2] | Published |
| 98 x 98 | 10,000 | 0 | -0.180573 | -0.18057 [2] | Published |

The variables include the points on the boundary. CUTEst counts them too, so these sizes are called 23, 75 and 100 there.

**The values in the COPS report are different:** -0.154824, -0.154984 and -0.155042 for 50 x 50, 50 x 75 and 50 x 100 points, where this model gives -0.180488, -0.180675 and -0.180742. The reason is a mistake in the COPS model. When it computes the average of $`q`$, it doesn't count the corners of the triangles correctly: it uses $`q_i + 2 q_{i+1}`$ instead of $`2 q_i + q_{i+1}`$ for half of the triangles, and $`2 q_i + 2 q_{i-1}`$ instead of $`2 q_i + q_{i-1}`$ for the others. The second one adds up to 4 corners instead of 3, so the energy is too high. We found this in the version of [COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl/blob/main/ext/COPSBenchmarkJuMP/bearing.jl). We could not get the original COPS files to check them. But with these weights, our model gives all three values in the report, up to the last digit, and the test checks it. CUTEst uses the correct weights.

## Source

- **Problem and data:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 16 and Table 16.2.
2. CUTEst, problem [JNLBRNG1](https://bitbucket.org/optrove/sif/raw/master/JNLBRNG1.SIF), which has the version of this problem from the MINPACK-2 collection.
