# Spacecraft orientation

A spacecraft turns slowly. It has to reach a new orientation in a fixed time and stop turning there. Choose the torque around each of its three axes at each point in time, so that the effort is as low as possible.

This is the problem `JUNKTURN` of the CUTEst collection [1]. It is from a paper by Tyatushkin, Zholudev and Erinchek [2], which refers to Junkins and Turner [3].

## Formulation

An orientation is written as a quaternion, which has four parts and a length of 1.

**Sets**

- $`t \in \{0, \dots, N\}`$: points in time
- $`p, r \in \{0, 1, 2, 3\}`$: parts of the orientation
- $`a \in \{1, 2, 3\}`$: axes. $`b`$ and $`c`$ are the other two.

**Parameters**

- $`h`$: length of a step (`step` in the code)
- $`\sigma_{par} \in \{-1, 0, 1\}`$: how turning around an axis changes the parts (`turn`)
- $`\beta_a`$: effect of a torque on the turning rate (`control`)
- $`\gamma_a`$: effect of the other two turning rates (`coupling`)
- $`q^0, q^N`$: orientation at the start and at the end (`start` and `end`)
- $`\omega^0`$: turning rate at the start (`start_rate`)

**Variables**

- $`q_{tp}`$: orientation (`part`)
- $`\omega_{ta}`$: turning rate around an axis (`rate`)
- $`u_{ta}`$: torque until the next point in time (`torque`)

**Model**

```math
\begin{aligned}
\min \quad & \frac{h}{2} \sum_{t < N} \sum_a u_{ta}^2 \\
\text{s.t.} \quad & q_{t+1,p} = q_{tp} + \frac{h}{2} \sum_{a,r} \sigma_{par}\, \bar\omega_{ta} \bar q_{tr} && \forall t < N,\ p \\
& \omega_{t+1,a} = \omega_{ta} + h \left( \beta_a u_{ta} + \gamma_a \bar\omega_{tb} \bar\omega_{tc} \right) && \forall t < N,\ a \\
& q_0 = q^0, \quad q_N = q^N, \quad \omega_0 = \omega^0, \quad \omega_N = 0
\end{aligned}
```

A bar means the average of a value at $`t`$ and at $`t + 1`$. The first constraint changes the orientation by the turning rates, and the second one changes the turning rates by the torques.

This midpoint rule keeps the length of the orientation exactly. The code therefore only fixes three parts at the end and the sign of the other one. It multiplies the objective by 10,000, because the effort is very small.

The model is nonconvex, and the solver looks for a local optimum.

**A problem in the source**

The source uses the orientation and rates at $`t + 1`$ instead of the averages. With this rule, each step makes the orientation shorter if the spacecraft turns. The orientation at the start has a length of 1, and the one at the end has a length of 1.000004 because its numbers are rounded. The end can therefore never be reached exactly, with any number of steps. A solver can only accept it as a small error.

We use the midpoint rule instead and make the length of the last orientation exactly 1. The source also leaves two of the three torques at the ends out of the objective.

## Run it

```bash
uv run python minlplib/spacecraft_orientation/gamspy_model.py       # 50 steps
uv run python minlplib/spacecraft_orientation/gamspy_model.py 200
```

The first one fits the demo license, and the second one needs a full license.

The only data is the number of steps, so there is no `instances.csv`. The other numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT found a local optimum for each size below.

| Steps | Variables | Constraints | Effort | Reference value | Type |
|---|---|---|---|---|---|
| 50 | 507 | 350 | 0.000018606 | 0.000018596 | Computed |
| 200 | 2,007 | 1,400 | 0.000018597 | 0.000018596 | Computed |

The reference value is for continuous time, so more steps get closer to it, and the test allows a difference of 0.1% for 50 steps. The test computes it without the model, from the conditions for an optimal control by Pontryagin. The test also applies the torques of the model with the more accurate Runge-Kutta method, and the spacecraft ends at rest in the right orientation.

The source lists 0.0000742 for 500 steps and 0.0000122 for 1,000 steps. These values can't be compared, because of the problem above. MINLPLib has the instance `junkturn`, but its numbers aren't those of the source.

## Source

- **Problem:** Tyatushkin, Zholudev and Erinchek [2]. We had no access to it, so the problem definition is the CUTEst file.
- **Data:** [`JUNKTURN.SIF`](https://raw.githubusercontent.com/ralna/SIF/master/JUNKTURN.SIF) of CUTEst, which has a [BSD-style license](DATA_LICENSE).

References:

1. N. I. M. Gould, D. Orban and Ph. L. Toint, "CUTEst: a Constrained and Unconstrained Testing Environment with safe threads for mathematical optimization", *Computational Optimization and Applications* 60, 3 (2015), pages 545-557.
2. A. I. Tyatushkin, A. I. Zholudev and N. M. Erinchek, "The gradient method for solving optimal control problems with phase constraints", in *System Modelling and Optimization*, Lecture Notes in Control and Information Sciences 180, Springer (1992), pages 456-464.
3. J. L. Junkins and J. D. Turner, "Optimal continuous torque attitude maneuvers", AIAA/AAS Astrodynamics Conference, Palo Alto (1978).
