# Points in a square

Place a number of points in a square, so that the two closest points are as far apart as possible. This is useful for experiments: with points that are spread well, a few trials cover all settings of two controls. It is also the same problem as packing equal circles in a square, where the points are the centers, which lie in a slightly smaller square.

These are the instances `pointpack02` to `pointpack14` with even numbers of points, and `maxmin` with 13 points, of MINLPLib [1-8].

## Formulation

**Sets**

- $`i, j \in I`$: points
- $`k \in K`$: the two coordinates

**Variables**

- $`x_{ik} \in [0, 1]`$: position of the point (`position` in the code)
- $`z \ge 0`$: smallest squared distance of two points (`distance`)

**Model**

```math
\begin{aligned}
\max \quad & z \\
\text{s.t.} \quad & \sum_{k \in K} \left( x_{ik} - x_{jk} \right)^2 \ge z && \forall i, j \in I, i < j
\end{aligned}
```

The squared distance avoids a square root, which has no derivative at 0. It is largest for the same points as the distance.

The constraints are nonconvex, and there are many local optima. The code therefore starts from 100 arrangements with random points and keeps the best solution.

The `pointpack` instances on MINLPLib also sort the points from right to left, put half of them in the right half of the square, and don't let the first point be below the second one. This avoids solutions that only differ in the numbers of the points or are mirrored. It helps to prove that a solution is optimal, but isn't needed to find one.

The instance `maxmin` also fixes one point in a corner. We don't, because it isn't clear in advance that a best arrangement has a point there. Our best solution has one, so the values can be compared.

## Run it

```bash
uv run python minlplib/points_in_a_square/gamspy_model.py               # pointpack08
uv run python minlplib/points_in_a_square/gamspy_model.py pointpack14
```

All instances fit the demo license. An instance is only a number of points, which is in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, found these local optima:

| Instance | Points | Variables | Constraints | Smallest squared distance | Reference value | Type | Best upper bound on MINLPLib |
|---|---|---|---|---|---|---|---|
| `pointpack02` | 2 | 5 | 1 | 2.00000 | 2.00000 [1] | Published | 2.00000 |
| `pointpack04` | 4 | 9 | 6 | 1.00000 | 1.00000 [2] | Published | 1.00000 |
| `pointpack06` | 6 | 13 | 15 | 0.36111 | 0.36111 [3] | Published | 0.36111 |
| `pointpack08` | 8 | 17 | 28 | 0.26795 | 0.26795 [4] | Published | 0.26795 |
| `pointpack10` | 10 | 21 | 45 | 0.17748 | 0.17748 [5] | Published | 0.17748 |
| `pointpack12` | 12 | 25 | 66 | 0.15111 | 0.15111 [6] | Published | 0.15111 |
| `maxmin` | 13 | 27 | 78 | 0.13403 | 0.13403 [7] | Published | 0.23820 |
| `pointpack14` | 14 | 29 | 91 | 0.12174 | 0.12174 [8] | Published | 0.14494 |

The upper bounds show that the solutions with up to 12 points are optimal. For `maxmin`, MINLPLib has the distance instead of its square: the best known one is 0.36610, and the bound is 0.48806.

General solvers have a hard time with these small problems. Special methods can do more: Markót proved with a computer which arrangements are best for 31, 32 and 33 circles, and all smaller numbers were solved before [9]. The paper doesn't list the values for 13 and 14 points, so we couldn't compare ours.

## Source

- **Problem:** the version for experiments is from Stinstra, den Hertog, Stehouwer and Vestjens [10], and Anstreicher [11] used the version with the squared distance to compare methods for finding bounds. We had no access to the papers, so the problem definition is the instances on MINLPLib and the model [`maxmin`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_maxmin.html) in the GAMS Model Library, © GAMS Development Corporation.
- **Data:** there is none besides the number of points.

References:

1. MINLPLib, instance [`pointpack02`](https://www.minlplib.org/pointpack02.html).
2. MINLPLib, instance [`pointpack04`](https://www.minlplib.org/pointpack04.html).
3. MINLPLib, instance [`pointpack06`](https://www.minlplib.org/pointpack06.html).
4. MINLPLib, instance [`pointpack08`](https://www.minlplib.org/pointpack08.html).
5. MINLPLib, instance [`pointpack10`](https://www.minlplib.org/pointpack10.html).
6. MINLPLib, instance [`pointpack12`](https://www.minlplib.org/pointpack12.html).
7. MINLPLib, instance [`maxmin`](https://www.minlplib.org/maxmin.html).
8. MINLPLib, instance [`pointpack14`](https://www.minlplib.org/pointpack14.html).
9. M. C. Markót, "Improved interval methods for solving circle packing problems in the unit square", *Journal of Global Optimization* 81, 3 (2021), pages 773-803. [DOI](https://doi.org/10.1007/s10898-021-01086-z)
10. E. Stinstra, D. den Hertog, P. Stehouwer and A. Vestjens, "Constrained Maximin Designs for Computer Experiments", *Technometrics* 45, 4 (2003), pages 340-346.
11. K. Anstreicher, "Semidefinite programming versus the reformulation-linearization technique for nonconvex quadratically constrained quadratic programming", *Journal of Global Optimization* 43, 2 (2009), pages 471-484.
