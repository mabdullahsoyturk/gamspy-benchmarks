# Parameter estimation with errors in all variables

Some points were measured, and a curve of a known kind should go through them. Usually only the measured y has an error. Here x has an error too. So correct both numbers of each point, such that all corrected points are on the curve. Find the curve that needs the smallest corrections.

These are the instances `ex8_4_1` and `ex8_4_3` of MINLPLib [1]. The first one fits a line to 10 points, and the second one a hyperbola to 25 points.

## Formulation

**Set**

- $`i \in I`$: points

**Parameters**

- $`\hat{x}_i, \hat{y}_i`$: measured numbers (`measured_x` and `measured_y` in the code)
- $`r = 0.5`$: largest correction (`data.reach`)

**Variables**

- $`x_i, y_i`$: corrected numbers (`x` and `y`)
- $`a, b`$: parameters of the curve (`a` and `b`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} \left( (x_i - \hat{x}_i)^2 + (y_i - \hat{y}_i)^2 \right) \\
\text{s.t.} \quad & y_i = a + b x_i && \forall i \in I \quad \text{(line)} \\
& y_i = a + \frac{1}{x_i - b} && \forall i \in I \quad \text{(hyperbola)} \\
& |x_i - \hat{x}_i| \le r,\ |y_i - \hat{y}_i| \le r && \forall i \in I
\end{aligned}
```

The constraint says that the corrected points are on the curve. Each instance has only one of the two versions. The parameters also have a least and a largest value, which are in [data_loader.py](data_loader.py).

Even for a line the model is not convex, because $`b`$ and $`x_i`$ are both variables. The solver starts with the measured points and with $`a`$ and $`b`$ in the middle of their ranges.

## Run it

```bash
uv run python minlplib/parameter_estimation/gamspy_model.py           # ex8_4_3
uv run python minlplib/parameter_estimation/gamspy_model.py ex8_4_1
```

Both fit the demo license. The points are in the folder [data](data), so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, found local optima. MINLPLib lists lower bounds that are equal to these values, so they are global optima.

| Instance | Variables | Constraints | Sum of squared errors | Curve | Reference value | Type |
|---|---|---|---|---|---|---|
| `ex8_4_1` | 22 | 10 | 0.618573 | $`y = 5.784 - 0.546 x`$ | 0.618573 [1] | Published |
| `ex8_4_3` | 52 | 25 | 0.00464972 | $`y = 2.069 + 1 / (x - 4.511)`$ | 0.00464972 [1] | Published |

For the line, there is also a formula. The least error is the smallest eigenvalue of the scatter matrix of the points, and a test compares both.

MINLPLib has more instances of this problem with other equations, such as `ex8_4_8` for the boiling of a mixture. We only include the two curves.

## Source

- **Problem:** Esposito and Floudas [2] and chapter 8 of the handbook [3]. We had no access to them, so the problem definition is the description and the equations in the files below.
- **Data:** the test problems [`ex8.4.1`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter8/ex8.4.1.gms) and [`ex8.4.3`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter8/ex8.4.3.gms) of the handbook, in the Internet Archive. They state no license. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instances [`ex8_4_1`](https://www.minlplib.org/ex8_4_1.html) and [`ex8_4_3`](https://www.minlplib.org/ex8_4_3.html).
2. W. R. Esposito and C. A. Floudas, "Global Optimization in Parameter Estimation of Nonlinear Algebraic Models via the Error-in-Variables Approach", *Industrial and Engineering Chemistry Research* 37, 5 (1998), pages 1841-1858.
3. C. A. Floudas and others, *Handbook of Test Problems in Local and Global Optimization*, Kluwer (1999).
