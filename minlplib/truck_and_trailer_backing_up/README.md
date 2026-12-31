# Truck and trailer backing up

A truck with a trailer has to back up to a dock. At the start and at the end, the place and the direction of the truck are given, and the trailer must be in line with it. Steer the truck so that the way is as short as possible.

This is the instance `truck` of MINLPLib [1]. The problem is from Bryson [2], and the discrete version is by Kraft [3].

## Formulation

The way is divided into $`N`$ steps of the same length. The length of the whole way is a variable. The length of the trailer is 1.

The model describes the way forwards: it starts at the dock and ends at the place where the truck is. The truck backs up on the same way in the other direction.

**Sets**

- $`T = \{0, \dots, N\}`$: points on the way

**Parameters**

- $`N`$: number of steps (`steps` in the code)
- $`U`$: largest steering (`most_steering`)
- $`\kappa`$: small cost for quick changes of the steering (`smoothing`)

**Variables**

- $`\psi_t`$: direction of the truck (`state`, part `direction`)
- $`\alpha_t`$: angle between truck and trailer (`state`, part `bend`)
- $`x_t, y_t`$: position of the truck, where the trailer is attached (`state`, parts `x` and `y`)
- $`u_t \in [-U, U]`$: steering (`steering`)
- $`\ell \ge 0`$: length of the way (`length`)

**Model**

```math
\begin{aligned}
\min \quad & \ell + \kappa \frac{N}{\ell} \sum_{t < N} (u_{t+1} - u_t)^2 \\
\text{s.t.} \quad & \psi_{t+1} - \psi_t = \frac{\ell}{2N} (u_{t+1} + u_t) && \forall t < N \\
& \alpha_{t+1} - \alpha_t = \frac{\ell}{2N} (u_{t+1} - \sin \alpha_{t+1} + u_t - \sin \alpha_t) && \forall t < N \\
& x_{t+1} - x_t = \frac{\ell}{2N} (\cos \psi_{t+1} + \cos \psi_t) && \forall t < N \\
& y_{t+1} - y_t = \frac{\ell}{2N} (\sin \psi_{t+1} + \sin \psi_t) && \forall t < N \\
& (\psi_0, \alpha_0, x_0, y_0) = (0, 0, 0, 0) \\
& (\psi_N, \alpha_N, x_N, y_N) = (-\tfrac{3}{4} \pi, 0, 1.3, -0.3)
\end{aligned}
```

The constraints say, in order:

1. The steering turns the truck.
2. The angle between truck and trailer grows if the truck turns, and it gets smaller because the trailer follows the truck. The trailer turns with $`\sin \alpha_t`$.
3. The truck moves in its direction, first for $`x`$ and then for $`y`$.
4. The start and the end are given.

Each step uses the average of the change at its two ends (trapezoidal rule).

The model has many local optima. The first solve has 100 steps and starts with the guess of the source: the truck moves in a straight line, and the steering goes from one limit to the other. Only the guess for the length is different: 5 instead of 1, because CONOPT finds no solution with 1. For more steps, the solution with 100 steps is the next start.

## Run it

```bash
uv run python minlplib/truck_and_trailer_backing_up/gamspy_model.py       # 100 steps
uv run python minlplib/truck_and_trailer_backing_up/gamspy_model.py 1000  # the instance of MINLPLib
```

The model with 100 steps fits the demo license. MINLPLib's 1,000 steps need a full license.

There is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT finds local optima. The value on MINLPLib is 0.0008% lower than ours, which is within our tolerance. On the best way, the angle between truck and trailer gets larger than 90°. The source has no limit for it.

| Steps | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| 100 | 506 | 400 | 5.90099 | | Computed |
| 1,000 | 5,006 | 4,000 | 5.89948 | 5.89943 [1] | Published |

The source leaves the first step out of the cost for quick changes. We use all steps, which makes no visible difference, because the factor is only $`10^{-8}`$.

## Source

- **Problem and data:** the files [`truck.mod`](http://dkraft.userweb.mwn.de/data/truck.mod) and [`truck.dat`](http://dkraft.userweb.mwn.de/data/truck.dat) by D. Kraft [3], which state no license. Only the numbers are used here.

References:

1. MINLPLib, instance [`truck`](https://www.minlplib.org/truck.html).
2. A. E. Bryson, *Dynamic Optimization*, Addison-Wesley (1999), problem 10.3.3.
3. D. Kraft, AMPL model `truck.mod`, Munich University of Applied Sciences (2004).
