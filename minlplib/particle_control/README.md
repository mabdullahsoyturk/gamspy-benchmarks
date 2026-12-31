# Particle control with bounded force

A particle slides over a plane without friction. At the start, it has a low speed along the x-axis. Choose the force that pushes it at each point in time, so that it ends far from the start but with a low speed. The force has a limit.

This is the problem `OPTMASS` of the CUTEst collection [1]. It is from a paper by Gawande and Dunn [2].

## Formulation

One unit of time is split into $`N`$ steps. As in the source, the particle moves for $`N + 1`$ of them.

**Sets**

- $`t \in \{0, \dots, N + 1\}`$: points in time
- $`a \in \{x, y\}`$: axes

**Parameters**

- $`h = 1 / N`$: length of a step (`step` in the code)
- $`v^0`$: speed at the start (`data.speed`)
- $`\pi`$: penalty for the speed at the end (`data.penalty`)

**Variables**

- $`x_{ta}`$: position of the particle (`position`)
- $`v_{ta}`$: its speed (`speed`)
- $`f_{ta}`$: force until the next point in time (`force`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_a \left( \pi v_{N+1,a}^2 - x_{N+1,a}^2 \right) \\
\text{s.t.} \quad & x_{t+1,a} = x_{ta} + h v_{ta} + \tfrac{1}{2} h^2 f_{ta} && \forall t \le N,\ a \in \{x, y\} \\
& v_{t+1,a} = v_{ta} + h f_{ta} && \forall t \le N,\ a \in \{x, y\} \\
& \sum_a f_{ta}^2 \le 1 && \forall t \le N \\
& x_{0a} = 0, \quad v_{0x} = v^0, \quad v_{0y} = 0
\end{aligned}
```

The objective makes the distance large and the speed small. The first two constraints say how the force moves the particle, and the third one limits the force.

The model is nonconvex, because it maximizes a distance. The solver looks for a local optimum.

## Run it

```bash
uv run python minlplib/particle_control/gamspy_model.py       # 10 steps
uv run python minlplib/particle_control/gamspy_model.py 100
```

Both fit the demo license.

The only data is the number of steps, so there is no `instances.csv`. The other numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for each size below.

| Steps | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| 10 | 70 | 55 | -0.189543 | -0.189543 | Computed |
| 100 | 610 | 505 | -0.126219 | -0.126219 | Computed |

In the solution, the particle stays on the x-axis. The force speeds it up as much as possible, and near the end it slows it down as much as possible. The reference value is the best result of all such movements, computed without the model. SCIP also proves that the result for 10 steps is optimal. BARON only reports a local optimum.

The source lists -0.04647 for 10 steps. Our solution is better and follows all rules of the source. MINLPLib has the instance `optmass`, but its numbers aren't those of the source, so its value can't be compared.

## Source

- **Problem:** Gawande and Dunn [2]. We had no access to it, so the problem definition is the CUTEst file.
- **Data:** [`OPTMASS.SIF`](https://raw.githubusercontent.com/ralna/SIF/master/OPTMASS.SIF) of CUTEst, which has a [BSD-style license](DATA_LICENSE).

References:

1. N. I. M. Gould, D. Orban and Ph. L. Toint, "CUTEst: a Constrained and Unconstrained Testing Environment with safe threads for mathematical optimization", *Computational Optimization and Applications* 60, 3 (2015), pages 545-557.
2. M. Gawande and J. Dunn, "A Projected Newton Method in a Cartesian Product of Balls", *Journal of Optimization Theory and Applications* 59, 1 (1988), pages 59-69.
