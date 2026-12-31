# Largest small polygon

Find the polygon with the largest area among all polygons with a given number of sides whose diameter is at most 1. The diameter is the largest distance between any two corners.

This is problem 1 of the COPS collection [1]. The answer is surprising: with an odd number of sides, the regular polygon is the best one. With an even number of sides, from six on, it isn't [2, Theorem 1].

## Formulation

The last corner is placed at the origin. Every other corner is described by its distance and direction from there.

**Sets**

- $`i, j \in \{1, \dots, n\}`$: corners, in order around the polygon

**Variables**

- $`r_i \in [0, 1]`$: distance of corner $`i`$ from the last corner (`radius` in the code)
- $`\theta_i \in [0, \pi]`$: direction of corner $`i`$, seen from the last corner (`angle` in the code)

The last corner has $`r_n = 0`$ and $`\theta_n = \pi`$. Directions up to $`\pi`$ are enough: the largest polygon has no dents, so all of it lies on one side of a line through any corner.

**Model**

```math
\begin{aligned}
\max \quad & \frac{1}{2} \sum_{i=1}^{n-1} r_i r_{i+1} \sin(\theta_{i+1} - \theta_i) \\
\text{s.t.} \quad & r_i^2 + r_j^2 - 2 r_i r_j \cos(\theta_j - \theta_i) \le 1 && \forall\, 1 \le i < j < n \\
& \theta_i \le \theta_{i+1} && \forall\, 1 \le i < n
\end{aligned}
```

- **Objective:** lines from the last corner to all others divide the polygon into triangles. The sum adds up their areas.
- **First constraint:** by the law of cosines, the left side is the squared distance between corners $`i`$ and $`j`$. The distance to the last corner is $`r_i`$, which is at most 1 already.
- **Second constraint:** the corners are in order.

## Starting point

The problem has many local optima, and a solver can report success at a poor one. In the COPS report, the areas that the solvers found for 100 sides range from 0.679 to 0.785. This model starts from the regular polygon:

```math
r_i = \sin\left(\frac{\pi i}{n}\right), \quad \theta_i = \frac{\pi i}{n}
```

## Run it

```bash
uv run python cops/largest_small_polygon/gamspy_model.py       # 10 sides
uv run python cops/largest_small_polygon/gamspy_model.py 12
```

Both fit the demo license. With more than 45 sides, the model needs a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Sides | Variables | Constraints | Area | Reference value | Type |
|---|---|---|---|---|---|
| 6 | 12 | 15 | 0.674981 | 0.674981 [2] | Published |
| 8 | 16 | 28 | 0.726868 | 0.726868 [2] | Published |
| 9 | 18 | 36 | 0.745619 | 0.745619 [2, Theorem 1] | Published |
| 10 | 20 | 45 | 0.749137 | 0.749137 [2] | Published |
| 12 | 24 | 66 | 0.760730 | 0.760730 [2] | Published |
| 50 | 100 | 1,225 | 0.784016 | 0.784015 [1] to 0.784106 [2] | Bounded |
| 100 | 200 | 4,950 | 0.785033 | 0.785023 [1] to 0.785075 [2] | Bounded |

For 50 and 100 sides, the optimum isn't known. The lower value is the best area in the COPS report, and the upper value is the bound from [2, Theorem 1]:

```math
\frac{n}{2} \left( \sin\frac{\pi}{n} - \tan\frac{\pi}{2n} \right)
```

Better polygons than ours are known for these sizes: [2] reports areas of 0.784077 for 50 sides and 0.785071 for 100.

## Source

- **Problem:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 1 and Table 1.2.
2. C. Bingane, ["Largest small polygons: a sequential convex optimization approach"](https://doi.org/10.1007/s11590-022-01887-5), *Optimization Letters* 17 (2023), 385–397, Table 1. [Free version](https://arxiv.org/abs/2009.07893v3).
