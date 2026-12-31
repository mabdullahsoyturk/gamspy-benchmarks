# Hanging chain

A chain of a given length hangs between two points at different heights. Find its shape, which is the one with the least potential energy.

This is problem 4 of the COPS collection [1]. The chain is 4 long. Its left end is at position 0 and height 1, and its right end is at position 1 and height 3.

## Continuous problem

Let $`x(t)`$ be the height of the chain at horizontal position $`t`$.

```math
\begin{aligned}
\min \quad & \int_0^1 x(t) \sqrt{1 + x'(t)^2} \, dt \\
\text{s.t.} \quad & \int_0^1 \sqrt{1 + x'(t)^2} \, dt = L \\
& x(0) = a, \quad x(1) = b
\end{aligned}
```

$`\sqrt{1 + x'(t)^2}`$ is the length of the chain per unit of horizontal distance. The objective adds up the height of every piece of the chain, weighted by its length.

## Formulation

A solver needs a finite number of variables, so the horizontal axis is divided into $`n`$ intervals of equal width. The heights and slopes at the points between them are the variables, and the trapezoidal rule approximates the integrals, as in the COPS report.

**Sets**

- $`i \in \{0, 1, \dots, n\}`$: points along the horizontal axis

**Parameters**

- $`n`$: number of intervals, and $`h = 1/n`$: width of each one (`width` in the code)
- $`L = 4`$: length of the chain
- $`a = 1`$, $`b = 3`$: heights of the left and right ends

**Variables**

- $`x_i`$: height of the chain at point $`i`$ (`height` in the code)
- $`u_i`$: slope of the chain at point $`i`$ (`slope` in the code)

**Model**

With $`s_i = \sqrt{1 + u_i^2}`$ (`stretch` in the code):

```math
\begin{aligned}
\min \quad & \sum_{i=0}^{n-1} \frac{h}{2} \left( x_i s_i + x_{i+1} s_{i+1} \right) \\
\text{s.t.} \quad & x_{i+1} = x_i + \frac{h}{2} (u_i + u_{i+1}) && \forall i = 0, \dots, n - 1 \\
& \sum_{i=0}^{n-1} \frac{h}{2} (s_i + s_{i+1}) = L \\
& x_0 = a, \quad x_n = b
\end{aligned}
```

The report also has variables for the energy and length up to each point. This model writes them as sums instead, which gives the same solution with half the variables.

The model is nonlinear, and the solver looks for a local optimum. It starts from the parabola that the report suggests.

## Run it

```bash
uv run python cops/hanging_chain/gamspy_model.py        # 400 intervals
uv run python cops/hanging_chain/gamspy_model.py 200
```

Both fit the demo license. With 800 intervals, the model needs a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Intervals | Variables | Constraints | Potential energy | Reference value | Type |
|---|---|---|---|---|---|
| 200 | 402 | 201 | 5.06892 | 5.06891 [1] | Published |
| 400 | 802 | 401 | 5.06862 | 5.06862 [1] | Published |
| 800 | 1,602 | 801 | 5.06852 | 5.06852 [1] | Published |

With 200 intervals, the difference in the last digit is about one part in a million, well within the relative tolerance of 0.0001 that the test uses.

The exact solution of the continuous problem is known: a curve called a catenary, with an energy of 5.06848. The test checks that the chain's shape approaches that curve as intervals are added. The largest difference in height is 0.026 with 200 intervals and 0.004 with 800. The trapezoidal rule counts the slopes at the two end points only half as much as the others, and the solver takes advantage of that. The effect is largest at the right end, where the chain is steepest.

## Source

- **Problem and data:** COPS 3.0 [1]. It was suggested by Hans Mittelmann.

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 4 and Table 4.2.
