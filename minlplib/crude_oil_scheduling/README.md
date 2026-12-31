# Crude oil operations scheduling

Ships bring crude oil to a refinery. The oil goes from a ship to a storage tank, from there to a charging tank, and from there to a distillation unit. The oils mix in the tanks. Each distillation unit works all the time. Choose which operations happen, when, and how much oil they move, with the largest value of the distilled oil.

These are the instances `crudeoil_lee1`, `crudeoil_lee2` and `crudeoil_lee4` of MINLPLib [1]. The last number in the name of an instance is the number of slots, for example `crudeoil_lee1_05`.

## Formulation

The schedule is a list of slots. Each slot has some operations. If two operations can't overlap, they aren't in the same slot, and their times follow the order of the slots.

**Sets**

- $`t \in T`$: slots in order
- $`V`$: operations. Each one moves oil from one place to another. $`V^U`$ unload a ship, and $`V^D`$ feed a distillation unit.
- $`R`$: storage tanks and charging tanks, $`S`$: ships in the order of their arrival, $`U`$: distillation units
- $`V^{\text{in}}_r, V^{\text{out}}_r`$: operations that fill a tank and that empty it
- $`C`$: crude oils, and $`K`$: their properties, for example the share of sulfur
- $`G`$: groups of operations that can't overlap (`groups`). Only one ship can unload, a tank can't be filled while oil leaves it, a charging tank feeds only one unit, and a unit gets oil from only one tank.

**Parameters**

- $`H`$: days, $`N^D`$: number of operations in $`V^D`$ in the schedule (`distillations`)
- $`p_c`$: value of a crude oil, $`\kappa_{ck}`$: its property (`value`, `quality`)
- $`O_v`$: largest amount, $`\rho^{\min}_v, \rho^{\max}_v`$: slowest and fastest rate in a day, $`n^{\min}_v, n^{\max}_v`$: how often the operation is used
- $`a_v`$: day when the ship arrives, $`Q_{vc}`$: its oil (`arrival`, `cargo`)
- $`L^0_{rc}`$: oil in a tank at the start, $`L^{\min}_r, L^{\max}_r`$: least and most oil (`first`, `least`, `most`)
- $`D_r`$: demand for each charging tank, $`\kappa^{\min}_{rk}, \kappa^{\max}_{rk}`$: limits for the properties of its oil

**Variables**

- $`x_{tv} \in \{0, 1\}`$: 1 if the operation is in the slot (`use`)
- $`b_{tv}, d_{tv} \ge 0`$: start and duration in days (`begin`, `duration`)
- $`q_{tvc} \ge 0`$: amount of each crude oil that the operation moves (`volume`)
- $`l_{trc} \ge 0`$: oil in a tank before the slot (`level`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{t} \sum_{v \in V^D} \sum_c p_c q_{tvc} \\
\text{s.t.} \quad & \sum_{v \in g} x_{tv} \le 1 && \forall t, g \in G \\
& \sum_{v \in g} \Big( b_{tv} + d_{tv} + \sum_{t < t'' < t'} d_{t''v} \Big) \le \sum_{v \in g} b_{t'v} + H \Big( 1 - \sum_{v \in g} x_{t'v} \Big) && \forall t < t', g \in G \\
& b_{tv} + d_{tv} \le H x_{tv}, \quad b_{tv} \ge a_v x_{tv} \ (v \in V^U) && \forall t, v \\
& \sum_{t} \sum_{v \text{ to } u} d_{tv} = H && \forall u \in U \\
& \rho^{\min}_v d_{tv} \le \sum_c q_{tvc} \le \rho^{\max}_v d_{tv}, \quad \sum_c q_{tvc} \le O_v x_{tv} && \forall t, v \\
& q_{tvc} = Q_{vc} x_{tv} && \forall t, v \in V^U, c \\
& l_{trc} = l_{t-1,rc} + \sum_{v \in V^{\text{in}}_r} q_{t-1,vc} - \sum_{v \in V^{\text{out}}_r} q_{t-1,vc}, \quad l_{1rc} = L^0_{rc} && \forall t, r, c \\
& L^{\min}_r \le \sum_c l_{trc} \le L^{\max}_r && \forall t, r \\
& \sum_t \sum_{v \in V^D \cap V^{\text{out}}_r} \sum_c q_{tvc} = D_r && \forall r \text{ with a demand} \\
& \kappa^{\min}_{rk} \sum_c q_{tvc} \le \sum_c \kappa_{ck} q_{tvc} \le \kappa^{\max}_{rk} \sum_c q_{tvc} && \forall t, v \in V^D \cap V^{\text{out}}_r, k \\
& q_{tvc} \sum_{c'} l_{trc'} = l_{trc} \sum_{c'} q_{tvc'} && \forall t, r, v \in V^{\text{out}}_r, c \\
& n^{\min}_v \le \sum_t x_{tv} \le n^{\max}_v \ \forall v, \quad \sum_{t} \sum_{v \in V^D} x_{tv} = N^D
\end{aligned}
```

The limits for the tanks also hold after the last slot. The last constraint for $`q`$ and $`l`$ is the mixing rule: oil that leaves a tank has the same mixture as the tank. It is the only nonlinear one.

There are three more rules. The ships unload in the order of their arrival. Each unit starts in the first slot. An operation can only be in a slot if an operation that can't overlap with it is in the slot before. Otherwise, it could also be in that slot.

**Two steps.** The model without the mixing rule is linear. CPLEX solves it, which gives the operations of each slot and an upper bound for the profit. For these operations, CONOPT then solves the exact model. If the result is equal to the bound, the schedule is optimal for this number of slots. Mouret and Grossmann also use these two steps.

## Run it

```bash
uv run python minlplib/crude_oil_scheduling/gamspy_model.py           # lee1 with 5 slots
uv run python minlplib/crude_oil_scheduling/gamspy_model.py lee4 5    # lee4 with 5 slots
```

`lee1` with 5 slots fits the demo license. The other instances in the table need a full license, because the exact model has more than 1,000 constraints. The numbers are in the folder [data](data), so there is no `instances.csv`.

## Results

| Instance | Days | Ships | Tanks | Units | Slots | Variables | Constraints (linear) | Constraints (exact) | Profit | Reference value | Type |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `lee1` | 8 | 2 | 4 | 1 | 5 | 360 | 575 | 695 | 79.75 | 79.75 [1] | Published |
| `lee2` | 10 | 3 | 6 | 2 | 5 | 810 | 1,098 | 1,428 | 96.170 | 96.170 [1] | Published |
| `lee2` | 10 | 3 | 6 | 2 | 6 | 972 | 1,357 | 1,753 | 101.175 | 101.175 [1] | Published |
| `lee4` | 15 | 3 | 10 | 3 | 5 | 1,445 | 1,592 | 2,232 | 132.548 | 132.548 [1] | Published |

The profit is equal to the upper bound in all four cases. So the schedules are optimal for these numbers of slots. More slots can give a better schedule, for example 6 instead of 5 for `lee2`.

`crudeoil_lee3` isn't included. In its file, the values of two crude oils are swapped with each other, and the linear model doesn't prove its best solution.

## Source

- **Problem and data:** Mouret and Grossmann [2]. The numbers are from their files `LeeCrudeOil1.gms`, `LeeCrudeOil2.gms` and `LeeCrudeOil4.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.
- **More about the method:** Mouret, Grossmann and Pestiaux [3]. We had no access to this paper.

References:

1. MINLPLib, instances [`crudeoil_lee1_05`](https://www.minlplib.org/crudeoil_lee1_05.html), [`crudeoil_lee2_05`](https://www.minlplib.org/crudeoil_lee2_05.html), [`crudeoil_lee2_06`](https://www.minlplib.org/crudeoil_lee2_06.html) and [`crudeoil_lee4_05`](https://www.minlplib.org/crudeoil_lee4_05.html).
2. S. Mouret and I. E. Grossmann, "Crude-oil Operations Scheduling", [minlp.org, problem 117](https://www.minlp.org/library/problem/index.php?i=117) (2010).
3. S. Mouret, I. E. Grossmann and P. Pestiaux, "A novel priority-slot based continuous-time formulation for crude-oil scheduling problems", *Industrial & Engineering Chemistry Research* 48 (2009), pages 8515-8528.
