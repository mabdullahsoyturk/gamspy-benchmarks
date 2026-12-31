# Elastic-plastic torsion

A very long bar with a square cross-section is twisted. Find the stress in the material. Where the stress is too large, the material doesn't spring back anymore, and this limits the stress.

This is problem 15 of the COPS collection [1]. It is a classic example of a problem with an obstacle [2].

## Continuous problem

The stress is described by the *stress potential* $`u(x, y)`$, a function on the cross-section $`D = [0, 1] \times [0, 1]`$: the steeper it is, the larger the stress. It is 0 on the boundary, and it can't be larger than the distance to the boundary. Among all such functions, find the one with the lowest energy:

```math
\min \int_D \left( \tfrac12 \lVert \nabla u \rVert^2 - c\, u \right) \quad \text{s.t. } |u(x, y)| \le \text{dist}((x, y), \partial D)
```

The number $`c = 5`$ is the angle by which the bar is twisted for each unit of length.

## Formulation

A grid divides the square into small rectangles, and each rectangle into two triangles. The function $`u`$ is linear on each triangle, so the variables are its values at the grid points.

**Sets**

- $`i \in \{0, \dots, n + 1\}`$, $`j \in \{0, \dots, m + 1\}`$: grid points across and up. The first and last ones are on the boundary.

**Parameters**

- $`w = 1 / (n + 1)`$, $`h = 1 / (m + 1)`$: width and height of a small rectangle (`width` and `height` in the code)
- $`c = 5`$: torsion angle for each unit of length (`twist` in the code)
- $`d_{ij}`$: distance from point $`(i, j)`$ to the boundary (`distance` in the code)

**Variables**

- $`u_{ij}`$: stress potential at point $`(i, j)`$, with $`-d_{ij} \le u_{ij} \le d_{ij}`$ (`stress` in the code)

**Model**

```math
\min \ w h \left( \frac12 \sum_{i \le n} \sum_{j} \left( \frac{u_{i+1,j} - u_{ij}}{w} \right)^2 + \frac12 \sum_{i} \sum_{j \le m} \left( \frac{u_{i,j+1} - u_{ij}}{h} \right)^2 - c \sum_{i,j} u_{ij} \right)
```

There are no constraints other than the bounds of the variables.

**Why there are no triangles:** the energy of a triangle has the squared slopes along its two short sides. Each line between two neighboring points inside the grid belongs to two triangles, and the lines on the boundary have a slope of 0. So the sum over all triangles is the same as this shorter sum over all lines. The test checks it.

The model is quadratic and convex, so a local optimum is also a global one. As in the report, the solver starts from the distance to the boundary.

## Run it

```bash
uv run python cops/elastic_plastic_torsion/gamspy_model.py          # 20 x 20 points inside
uv run python cops/elastic_plastic_torsion/gamspy_model.py 50 100
```

The first one fits the demo license, and the second one needs a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, found the optimum for every size below. It reports local optima, but they are global ones because the model is convex.

| Points inside | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| 20 x 20 | 484 | 0 | -0.416113 | -0.41611 [3] | Published |
| 50 x 50 | 2,704 | 0 | -0.418088 | -0.418087 [1] | Published |
| 50 x 75 | 4,004 | 0 | -0.418199 | -0.418199 [1] | Published |
| 50 x 100 | 5,304 | 0 | -0.418239 | -0.418239 [1] | Published |

The variables include the points on the boundary, where the value is fixed to 0.

## Source

- **Problem and data:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 15 and Table 15.2.
2. R. Glowinski, *Numerical Methods for Nonlinear Variational Problems*, Springer (1984), pages 41–46.
3. CUTEst, problem [TORSIONA](https://bitbucket.org/optrove/sif/raw/master/TORSIONA.SIF), which has the version of this problem from the MINPACK-2 collection. Its grid with 22 x 22 points includes the boundary.
