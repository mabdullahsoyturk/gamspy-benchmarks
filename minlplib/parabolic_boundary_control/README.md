# Parabolic boundary control

A rod is cold at the start. Its right end can be heated or cooled, and no heat gets out at the left end. The right end also loses heat, and it loses more the hotter it is. Decide how to heat it over time so that the rod has a wanted temperature at the end. Heating and cooling cost a little.

This is the instance `parabol5_2_2` of MINLPLib [1], which is example 5.2-II of Mittelmann [2]. The problem was suggested by Goldberg and Tröltzsch [3].

## Formulation

The temperature $`y(x, t)`$ depends on the point $`x \in [0, 1]`$ and on the time $`t \in [0, T]`$ with $`T = 1.58`$. The heating is $`u(t)`$.

```math
\begin{aligned}
\min \quad & \frac{1}{2} \int_0^1 \left( y(x, T) - \frac{1 - x^2}{2} \right)^2 dx + \frac{a}{2} \int_0^T u(t)^2 dt \\
\text{s.t.} \quad & \frac{\partial y}{\partial t} = \frac{\partial^2 y}{\partial x^2} \\
& y(x, 0) = 0 \\
& \frac{\partial y}{\partial x}(0, t) = 0 \\
& \frac{\partial y}{\partial x}(1, t) = u(t) - y(1, t)^2 \\
& -1 \le u(t) \le 1,\quad 0 \le y(x, t) \le 1
\end{aligned}
```

The first part of the objective is the difference to the wanted temperature, and the second one is the effort, with $`a = 0.001`$ (`CONTROL_COST` in the code). The constraints say, in order:

1. Heat flows along the rod (heat equation).
2. The rod is cold at the start.
3. No heat gets out at the left end.
4. The right end is heated and loses the square of its temperature.

### On a grid

The rod and the time are divided into $`n`$ intervals each, with $`h = 1 / n`$ and $`\tau = T / n`$. The variables are $`y_{tx}`$ (`y`) and $`u_t`$ (`heat`) for the points $`t, x \in \{0, \dots, n\}`$.

```math
\begin{aligned}
\min \quad & \frac{h}{2} \sum_{x = 0}^{n} \omega_x \left( y_{nx} - \frac{1 - (x h)^2}{2} \right)^2 + \frac{a \tau}{2} \sum_{t = 1}^{n} \omega'_t u_t^2 \\
\text{s.t.} \quad & \frac{y_{t+1,x} - y_{tx}}{\tau} = \frac{D_{tx} + D_{t+1,x}}{2 h^2} && 0 \le t < n,\ 0 < x < n \\
& y_{0x} = 0 && 0 \le x \le n \\
& 3 y_{t0} - 4 y_{t1} + y_{t2} = 0 && 1 \le t \le n \\
& \frac{3 y_{tn} - 4 y_{t,n-1} + y_{t,n-2}}{2 h} = u_t - y_{tn}^2 && 1 \le t \le n
\end{aligned}
```

Here $`D_{tx} = y_{t,x-1} - 2 y_{tx} + y_{t,x+1}`$ is the curvature. The weights $`\omega_x`$ (`share`) are 0.5 for the first and the last point and 1 for the others. The weights $`\omega'_t`$ are 0.5 for the last point and 1 for the others.

### In rounds

Only the squared temperature $`y_{tn}^2`$ makes the model difficult. The code replaces it by its tangent $`2 g_t y_{tn} - g_t^2`$ at a guess $`g_t`$ (`guess`). Then the model is convex. After each solve, the temperatures are the new guess. When they don't change any more, the tangent is exact at the solution. So the solution meets the constraints and the first-order optimality conditions of the original model.

## Run it

```bash
uv run python minlplib/parabolic_boundary_control/gamspy_model.py        # 20 intervals
uv run python minlplib/parabolic_boundary_control/gamspy_model.py 200    # parabol5_2_2
```

The first one fits the demo license, and the second one needs a full license. The only data are the numbers above, so there is no `instances.csv` and no data loader.

## Results

CPLEX solves each round to optimality.

| Instance | Intervals | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|---|
| | 20 | 461 | 420 | 0.00051123 | - | |
| `parabol5_2_2` | 200 | 40,601 | 40,200 | 0.00051332 | 0.00051332 [1] | Published |

MINLPLib lists a lower bound that is equal to its value, so this is the global optimum.

The rod is heated with about 0.6 at first and with up to 0.84 later. For the last fifth of a time unit, the right end is cooled as much as possible, because the wanted temperature is 0 there.

There is no reference for 20 intervals. There, a test simulates the rod with the heating of the solution, and checks that small changes of the heating are not better.

MINLPLib has more instances of this kind. In `parabol5_2_3`, the rod can't be hotter than 0.675. `parabol5_2_4` has another equation, and `parabol_p` has more terms that were made up so that its solution is known. We only include `parabol5_2_2`.

## Source

- **Problem and data:** the file `cont5_2_2.mod` in the collection of [parabolic control problems](https://plato.asu.edu/ftp/ampl_files/parabol_ampl/) of H. D. Mittelmann. It states no license. Only the numbers and the equations are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`parabol5_2_2`](https://www.minlplib.org/parabol5_2_2.html).
2. H. D. Mittelmann, "Sufficient Optimality for Discretized Parabolic and Elliptic Control Problems", in *Fast Solution of Discretized Optimization Problems*, Birkhäuser, Basel (2001).
3. H. Goldberg and F. Tröltzsch, "On a Lagrange-Newton method for a nonlinear parabolic boundary control problem", *Optimization Methods and Software* 8 (1998), pages 225-247.
