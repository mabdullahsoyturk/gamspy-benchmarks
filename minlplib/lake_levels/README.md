# Water levels of lakes

Water flows through five connected lakes in Canada, from one to the next. For each lake and period, there is a target for the amount of water in the lake and for its outflow. Choose both for six periods, so that they stay as close to the targets as possible.

This is the instance `lakes` of MINLPLib [1], which is the problem `LAKES` of the CUTEst collection [2].

## Formulation

**Sets**

- $`t \in T`$: periods, where the last one is followed by the first one
- $`k \in K = \{1, \dots, 5\}`$: lakes, in the direction of the water

**Parameters**

- $`\hat{s}_{tk}`$: target for the storage (`storage_target` in the code)
- $`\hat{q}_{tk}`$: target for the outflow (`outflow_target`)
- $`g_{tk}`$: change of the water from outside (`inflow`), for example from rain, rivers and evaporation. The source only has the numbers. Some are negative.
- $`A_k`$: storage that raises the level of the lake by 1 (`data.area`)

**Variables**

- $`s_{tk}`$: storage at the start of a period (`storage`)
- $`q_{tk}`$: outflow during a period (`outflow`)

**Model**

```math
\begin{aligned}
\min \quad & \frac{1}{1000} \sum_{t \in T} \sum_{k \in K} \left( (s_{tk} - \hat{s}_{tk})^2 + (q_{tk} - \hat{q}_{tk})^2 \right) \\
\text{s.t.} \quad & s_{t+1,k} = s_{tk} + g_{tk} + q_{t,k-1} - q_{tk} && \forall t \in T, k \in K \\
& q_{t2} = 0.0841168 \left( \frac{h_{t2} + h_{t3}}{2} - 543.4 \right)^2 \sqrt{h_{t2} - h_{t3}} && \forall t \in T \\
& q_{t3} = 0.1280849 \left( h_{t3} - 543.4 \right)^2 \sqrt{h_{t3} - h_{t4}} && \forall t \in T \\
& q_{t4} = 0.2605 \left( h_{t4} - 550.11 \right)^{2.2} && \forall t \in T
\end{aligned}
```

Here, $`h_{tk} = s_{tk} / A_k`$ is the level of a lake, and $`q_{t0} = 0`$.

The first constraint is the balance of the water. After the last period, the lakes are as full as at the start. The others say that nobody controls the outflow of lakes 2, 3 and 4, because it follows from the levels. The outflow of lakes 1 and 5 can be chosen freely.

The model is nonconvex, and the solver looks for a local optimum. The targets are the start.

The source has extra variables for the differences of the levels. They aren't needed here. It also says that the terms under the roots are at least 0.0001, which is far from the best solution. Its objective isn't divided by 1,000, but that of MINLPLib is.

**A mistake in the source**

In the first period, the source uses the target of lake 5, 232.252, for the outflow of lake 1 as well. Its list of numbers has another value for lake 1, 83.728, but it is never used. That one fits the later periods, where the targets are between 65 and 84. MINLPLib has the same mistake. We keep it, so that the result can be compared, and also solve the corrected problem.

## Run it

```bash
uv run python minlplib/lake_levels/gamspy_model.py
```

Add `corrected` to use the right target. The model fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py), and those of the outflow in [gamspy_model.py](gamspy_model.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a solution but can't prove that it is optimal.

| Instance | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| `lakes` | 60 | 48 | 350.5248 | 350.5248 [1] | Published |
| `lakes`, corrected | 60 | 48 | 339.5716 | - | Calculated here |

MINLPLib lists a lower bound of 350.5215, so no solution of `lakes` is better by more than 0.001 %.

In the last period, the best outflow of lake 1 is negative in both cases. The source allows this, although water can't flow back.

## Source

- **Problem:** the description in the file of CUTEst [2]. It is by S. Jafar Sadjadi, University of Waterloo, and the file is by Nick Gould and S. Jafar Sadjadi (1995). It gives no units and doesn't name the lakes.
- **Data:** the same [file](https://raw.githubusercontent.com/ralna/SIF/master/LAKES.SIF). CUTEst has a [BSD-style license](DATA_LICENSE). Only the numbers are used here.

References:

1. MINLPLib, instance [`lakes`](https://www.minlplib.org/lakes.html).
2. CUTEst, problem [`LAKES`](https://raw.githubusercontent.com/ralna/SIF/master/LAKES.SIF). There is also a [version in AMPL](https://vanderbei.princeton.edu/ampl/nlmodels/cute/lakes.mod).
