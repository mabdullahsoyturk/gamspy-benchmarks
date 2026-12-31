# Train control with minimum energy

A train has to reach the end of a flat track in a given time and stop there. Choose the forces of the engine and the brakes at each point in time, so that the train uses as little energy as possible.

This is the problem `TRAINF` of the CUTEst collection [1]. It is from a report by Kautsky and Nichols [2].

## Formulation

**Sets**

- $`t \in \{0, \dots, N\}`$: points in time

**Parameters**

- $`h`$: length of a step (`step` in the code)
- $`L`$: length of the track (`data.length`)
- $`\overline{p}`$: most force of the engine (`data.most_power`)
- $`\overline{b}`$: most force of the brakes (`data.most_braking`)
- $`r_0, r_1, r_2`$: drag, a constant part and parts for the speed and its square (`data.drag`)

**Variables**

- $`x_t`$: position of the train (`position`)
- $`v_t`$: its speed (`speed`)
- $`p_t \in [0, \overline{p}]`$: force of the engine (`engine`)
- $`b_t \in [0, \overline{b}]`$: force of the brakes (`brake`)

**Model**

```math
\begin{aligned}
\min \quad & h \sum_{t=0}^{N} p_t v_t \\
\text{s.t.} \quad & x_{t+1} - x_t = \frac{h}{2} (v_t + v_{t+1}) && \forall t < N \\
& v_{t+1} - v_t = \frac{h}{2} (a_t + a_{t+1}) \quad \text{with } a_t = p_t - b_t - r_0 - r_1 v_t - r_2 v_t^2 && \forall t < N \\
& x_0 = 0, \quad v_0 = 0, \quad x_N = L, \quad v_N = 0 \\
& p_0 = \overline{p}, \quad b_0 = 0, \quad p_N = 0, \quad b_N = \overline{b}
\end{aligned}
```

The objective is the energy of the engine. The first two constraints say how the speed moves the train and how the forces change the speed. They use the trapezoidal rule. As in the source, the train starts at full power and stops with full brakes.

The model is nonconvex, and the solver looks for a local optimum.

## Run it

```bash
uv run python minlplib/train_control/gamspy_model.py       # 100 steps
uv run python minlplib/train_control/gamspy_model.py 1000
```

The first one fits the demo license, and the second one needs a full license.

The only data is the number of steps, so there is no `instances.csv`. The other numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for each size below.

| Steps | Variables | Constraints | Energy | Reference value | Type |
|---|---|---|---|---|---|
| 100 | 404 | 200 | 3.10267 | 3.10338 | Computed |
| 1,000 | 4,004 | 2,000 | 3.10338 | 3.10338 | Computed |

The reference value is for continuous time, so more steps get closer to it. With 100 steps, the difference is 0.02 %. The reference value is computed without the model, for a train that first goes at full power, may then keep its speed, rolls without power and brakes at the end. In the best solution, the train never keeps its speed, because the time is short.

The source lists 3.09752, but not the number of steps. None of the numbers of steps in the source from 11 to 1,001 gives this value. The closest that we found is 3.09748 with 43 steps. MINLPLib has the instance `trainf`, but its numbers aren't those of the source, so its value can't be compared.

## Source

- **Problem:** Kautsky and Nichols [2]. We had no access to it, so the problem definition is the CUTEst file.
- **Data:** [`TRAINF.SIF`](https://raw.githubusercontent.com/ralna/SIF/master/TRAINF.SIF) of CUTEst, which has a [BSD-style license](DATA_LICENSE). It has three pairs of time and length, and we use the one that is switched on.

References:

1. N. I. M. Gould, D. Orban and Ph. L. Toint, "CUTEst: a Constrained and Unconstrained Testing Environment with safe threads for mathematical optimization", *Computational Optimization and Applications* 60, 3 (2015), pages 545-557.
2. J. Kautsky and N. K. Nichols, "OTEP-2: Optimal Train Energy Programme, mark 2", Numerical Analysis Report NA/4/83, Department of Mathematics, University of Reading (1983).
