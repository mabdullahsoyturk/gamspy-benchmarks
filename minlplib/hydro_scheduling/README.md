# Cascaded hydro scheduling

Some hydro plants are on the same river, each with its own reservoir. The water that flows through a plant arrives in the next reservoir. Decide for each hour of a day which plants run and how much water they use, so that the electricity earns as much as possible. It is best to keep the water while electricity is cheap.

These are the instances `hydroenergy1` to `hydroenergy3` of MINLPLib [1], with the first two, the first four and all seven plants. The problem in [hydrothermal_scheduling](../hydrothermal_scheduling/README.md) also has thermal plants, but no prices.

## Formulation

**Sets**

- $`i, j \in I`$: plants
- $`t \in T = \{1, \dots, 24\}`$: hours
- $`B_i`$: next plant on the river, or empty (`below` in the code)

**Parameters**

- $`p_t`$: price of electricity (`price`)
- $`\beta_i, \alpha_i, \gamma_i`$: energy from a million m³ of water, how much it grows for each meter of water, and how many meters a million m³ in the reservoir make (`base_yield`, `level_effect` and `level_per_volume`)
- $`a_{it}`$: water that arrives from outside (`inflow`)
- $`V_i^{\min}, V_i^{\max}, V_i^0`$: limits of the water in the reservoir, and water at the start
- $`Q_i^{\min}, Q_i^{\max}`$: limits of the flow through a plant that runs
- $`P_i^{\min}, P_i^{\max}`$: limits of its power

**Variables**

- $`u_{it} \in \{0, 1\}`$: 1 if the plant runs (`run`)
- $`z_{it} \ge 0`$: 1 if it is switched on (`begin`)
- $`w_{it} \ge 0`$: power (`power`)
- $`q_{it}, s_{it} \ge 0`$: water that flows through the plant, or past it (`flow` and `spill`)
- $`V_i^{\min} \le v_{it} \le V_i^{\max}`$: water in the reservoir at the end of the hour (`volume`)

**Model**

The energy from a million m³ depends on two water levels. A full reservoir is good, but a full next reservoir is bad, because the water then falls less deep:

```math
y_{it} = \beta_i + \alpha_i \Big( \gamma_i v_{it} - \sum_{j \in B_i} \gamma_j v_{jt} \Big)
```

```math
\begin{aligned}
\max \quad & \sum_{i \in I} \sum_{t \in T} \left( p_t w_{it} - 2.5 P_i^{\max} z_{it} \right) \\
\text{s.t.} \quad & v_{it} = v_{i,t-1} + a_{it} + \sum_{j:\ i \in B_j} (q_{jt} + s_{jt}) - q_{it} - s_{it} && \forall i \in I,\ t \in T \\
& Q_i^{\min} u_{it} \le q_{it} \le Q_i^{\max} u_{it} && \forall i \in I,\ t \in T \\
& P_i^{\min} u_{it} \le w_{it} \le P_i^{\max} u_{it} && \forall i \in I,\ t \in T \\
& \left| q_{it} - q_{i,t-1} \right| \le 0.5 Q_i^{\max} && \forall i \in I,\ t \ge 2 \\
& z_{it} \ge u_{it} - u_{i,t-1} && \forall i \in I,\ t \in T \\
& w_{it} = y_{it} q_{it} && \forall i \in I,\ t \in T \\
& v_{i0} = v_{i,24} = V_i^0 && \forall i \in I
\end{aligned}
```

The constraints say, in order:

1. The water in a reservoir changes with all flows.
2. A plant that runs has a least and a largest flow.
3. The same holds for its power.
4. The flow can't change too fast.
5. Switching a plant on costs money. No plant runs before the first hour.
6. This is the power.
7. At the end of the day, each reservoir has as much water as at the start.

The sixth constraint is a product of two variables, so the model isn't convex. The code solves it in rounds:

1. Replace the product by a linear function that is close to it near the last solution. The first round uses the yields at the start.
2. Solve this linear model with CPLEX. It says which plants run in which hours.
3. Solve the exact model for this choice with CONOPT.

The code does five rounds and keeps the best solution.

## Run it

```bash
uv run python minlplib/hydro_scheduling/gamspy_model.py                 # hydroenergy1
uv run python minlplib/hydro_scheduling/gamspy_model.py hydroenergy3
```

The first two instances fit the demo license. The numbers are in the folder [data](data), so there is no `instances.csv`.

## Results

These solutions are not proven to be the best. MINLPLib lists an upper bound of 209,721.02 for the first instance, so this one is the global optimum. For the others, its best upper bounds are 371,821.52 and 753,043.39.

| Instance | Plants | Variables | Constraints | Profit | Reference value | Type |
|---|---|---|---|---|---|---|
| `hydroenergy1` | 2 | 288 | 428 | 209,721.01 | 209,721.01 [1] | Published |
| `hydroenergy2` | 4 | 576 | 856 | 371,811.85 | 371,811.85 [1] | Published |
| `hydroenergy3` | 7 | 1,008 | 1,498 | 744,963.72 | 744,963.72 [1] | Published |

The sizes are those of the exact model. For the first two instances, the first round already finds the solution. For the third one, it takes five rounds, and some rounds are worse than the one before.

## Source

- **Problem and data:** Castro [2]. The numbers are from the file `MINLP_EX3.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.

References:

1. MINLPLib, instances [`hydroenergy1`](https://www.minlplib.org/hydroenergy1.html), [`hydroenergy2`](https://www.minlplib.org/hydroenergy2.html) and [`hydroenergy3`](https://www.minlplib.org/hydroenergy3.html).
2. P. M. Castro, "Hydro Energy System Scheduling", [minlp.org, problem 181](https://www.minlp.org/library/problem/index.php?i=181) (2014).
