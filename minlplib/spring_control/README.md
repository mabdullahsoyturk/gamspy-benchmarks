# Damped spring and mass control

A mass hangs on a spring and is pulled away from its point of rest. Choose the force that pushes the mass at each point in time, so that it gets back to rest as fast as possible. The force and the speed have limits.

This is the problem `OPTCDEG2` of the CUTEst collection [1]. It is from a paper by Murtagh and Saunders [2].

## Formulation

**Sets**

- $`t \in \{0, \dots, N\}`$: points in time

**Parameters**

- $`h`$: length of a step (`step` in the code)
- $`x^0`$: position at the start (`data.start`)
- $`k`$: force of the spring for a distance of 1 (`data.spring`)
- $`c`$: damping force for a speed of 1 (`data.damping`)
- $`\underline{v}`$: least speed (`data.least_speed`)
- $`\overline{f}`$: most force in each direction (`data.most_force`)

**Variables**

- $`x_t`$: position of the mass (`position`). It is 0 at the point of rest.
- $`v_t \ge \underline{v}`$: its speed (`speed`). It is negative on the way back.
- $`f_t \in [-\overline{f}, \overline{f}]`$: force until the next point in time (`force`)

**Model**

```math
\begin{aligned}
\min \quad & \frac{h}{2} \sum_{t=0}^{N} x_t^2 \\
\text{s.t.} \quad & x_{t+1} = x_t + h v_t && \forall t < N \\
& v_{t+1} = v_t + h \left( f_t - k x_t - c v_t^2 \right) && \forall t < N \\
& x_0 = x^0, \quad v_0 = 0, \quad v_N = 0
\end{aligned}
```

The objective is small if the mass is soon close to its point of rest. The first constraint moves the mass, and the second one changes its speed by the force, the spring and the damping. At the end, the mass doesn't move.

As in the source, the damping always pushes in the negative direction. On the way back, the speed is negative, so the damping makes the mass faster instead of slower.

The model is nonconvex, and the solver looks for a local optimum.

## Run it

```bash
uv run python minlplib/spring_control/gamspy_model.py       # 40 steps
uv run python minlplib/spring_control/gamspy_model.py 100
```

Both fit the demo license. With 400 steps, the model needs a full license.

The only data is the number of steps, so there is no `instances.csv`. The other numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for each size below.

| Steps | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| 10 | 32 | 20 | 340.6053 | 340.6053 [1] | Published |
| 40 | 122 | 80 | 253.2756 | 253.2756 [1] | Published |
| 100 | 302 | 200 | 237.2764 | 237.2764 [1] | Published |
| 400 | 1,202 | 800 | 229.5734 | 229.573 [1] | Published |

MINLPLib has the instance `optcdeg2`, but its numbers aren't those of the source, so its value can't be compared.

## Source

- **Problem:** Murtagh and Saunders [2], example 5.11. We had no access to it, so the problem definition is the CUTEst file.
- **Data:** [`OPTCDEG2.SIF`](https://raw.githubusercontent.com/ralna/SIF/master/OPTCDEG2.SIF) of CUTEst, which has a [BSD-style license](DATA_LICENSE). It corrects an older version, which was only right for 100 steps.

References:

1. N. I. M. Gould, D. Orban and Ph. L. Toint, "CUTEst: a Constrained and Unconstrained Testing Environment with safe threads for mathematical optimization", *Computational Optimization and Applications* 60, 3 (2015), pages 545-557.
2. B. A. Murtagh and M. A. Saunders, "A projected Lagrangian algorithm and its implementation for sparse nonlinear constraints", *Mathematical Programming Studies* 16 (1982), pages 84-117.
