# Optimal cam shape

A cam is a disk that is not round. When it turns, its tip pushes a valve open. Find the shape that opens the valve as far as possible, on average over the part of the turn where the cam isn't round.

This is problem 3 of the COPS collection [1], which goes back to Anitescu and Serban [2]. Three rules limit the shape:

- The radius of the cam is between 1 and 2.
- The cam has no dents, so it is convex.
- The radius changes by at most 1.5 per radian.

## Formulation

The cam is round over 6/5 π of its turn, where its radius is 1. Its two sides are the same, so only one side of the rest is needed. It covers an angle of 2/5 π, up to the tip, where the radius is 2. This angle is divided into $`n + 1`$ equal steps, and the radius is chosen in the $`n`$ directions between them.

**Sets**

- $`i \in \{-1, 0, \dots, n + 2\}`$: directions. Directions $`-1`$ and $`0`$ are in the round part, $`1`$ to $`n`$ are the side to choose (`side` in the code), $`n + 1`$ is the tip, and $`n + 2`$ is on the other side.

**Parameters**

- $`\theta = \frac{2 \pi}{5 (n + 1)}`$: angle between two directions (`angle` in the code)
- $`R^{\min} = 1`$, $`R^{\max} = 2`$: smallest and largest radius
- $`\alpha = 1.5`$: most that the radius can change per radian (`slope` in the code)
- $`v = 1`$: a measure for the size of the valve

**Variables**

- $`r_i`$: radius of the cam in direction $`i`$, with $`R^{\min} \le r_i \le R^{\max}`$

**Model**

```math
\begin{aligned}
\max \quad & \frac{\pi v^2}{n} \sum_{i=1}^{n} r_i \\
\text{s.t.} \quad & 2 \cos(\theta)\, r_{i-1} r_{i+1} \le r_i (r_{i-1} + r_{i+1}) && \forall i = 0, \dots, n + 1 \\
& r_{i+1} - r_i \le \alpha \theta && \forall i = -1, \dots, n + 1 \\
& r_i - r_{i+1} \le \alpha \theta && \forall i = -1, \dots, n + 1 \\
& r_{n+2} = r_n \\
& r_{-1} = r_0 = R^{\min}, \quad r_{n+1} = R^{\max}
\end{aligned}
```

The report only limits the change of the radius from direction 0 to $`n + 1`$. The other two steps are between equal radii or repeat an earlier step, so this makes no difference.

**No dents:** the first constraint compares areas. Three neighboring points and the center of the cam make two triangles, one on each side of the middle point. If the middle point is not in a dent, these two together are at least as large as the triangle of the two outer points and the center. A triangle with sides $`a`$ and $`b`$ and an angle $`\theta`$ between them has the area $`\frac12 a b \sin \theta`$. Since $`\sin 2 \theta = 2 \sin \theta \cos \theta`$, the sines cancel.

The model is nonlinear, and the solver looks for a local optimum. As in the report, it starts with a radius of 1.5 in directions 1 to $`n`$.

## Run it

```bash
uv run python cops/optimal_cam_shape/gamspy_model.py        # 300 directions
uv run python cops/optimal_cam_shape/gamspy_model.py 800
```

The first one fits the demo license. The three sizes in the COPS report need a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Directions | Variables | Constraints | Valve opening | Reference value | Type |
|---|---|---|---|---|---|
| 300 | 304 | 909 | 4.27663 | 4.27663 | Bounded |
| 800 | 804 | 2,409 | 4.27427 | 4.27427 [1] | Published |
| 1,000 | 1,004 | 3,009 | 4.27399 | 4.27399 [1] | Published |
| 1,200 | 1,204 | 3,609 | 4.27380 | 4.27380 [1] | Published |

These local optima are also the best possible ones. Each of the rules limits how large the radius can be:

1. Starting at the round part, the cam can at most follow a straight line. Anything outside this line would be a dent at an earlier point.
2. The radius can't grow by more than $`\alpha \theta`$ from one direction to the next.
3. The radius is at most 2.

The test takes the smallest of these limits in each direction, one after another. The result is a cam that follows all the rules, so it is the best one, and the solver finds the same valve opening. For 300 directions, which the report doesn't have, this is the reference value.

## Source

- **Problem and data:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 3 and Table 3.2.
2. M. Anitescu and R. Serban, "A sparse superlinearly convergent SQP with applications to two-dimensional shape optimization", Argonne National Laboratory, Preprint ANL/MCS-P706-0198 (1998).
