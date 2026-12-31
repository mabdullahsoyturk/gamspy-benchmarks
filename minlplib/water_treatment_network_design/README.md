# Water treatment network design

A plant has several streams of waste water with different contaminants. Treatment units remove some of them, and each unit is good at other contaminants. Decide which units to build and how the water flows through them, so that the water that leaves the plant is clean enough. A unit costs more if more water flows through it.

These are the instances `watertreatnd_flow` and `watertreatnd_conc` of MINLPLib [1]. Both are the same problem in different formulations.

## Formulation

**Sets**

- $`i \in I`$: streams of waste water
- $`j \in J`$: contaminants
- $`k, q \in K`$: treatment units

**Parameters**

- $`W_i`$: flow of the stream (`water` in the code)
- $`c_{ij}`$: amount of the contaminant for each unit of water in the stream (`contamination`)
- $`r_{kj}`$: share of the contaminant that the unit removes (`removal`)
- $`T_j`$: largest flow of the contaminant that leaves the plant (`limit`)
- $`L_k`$: least flow through a unit that is built (`least_flow`)
- $`U`$: largest flow through a unit (`data.most_flow`)
- $`\beta_k, \theta_k`$: operating cost and investment cost (`operating_cost` and `investment_cost`)

**Variables**, all $`\ge 0`$

- $`y_k \in \{0, 1\}`$: 1 if the unit is built (`build`)
- $`x_{ik}`$: flow from a stream to a unit (`into`)
- $`a_i`$: flow from a stream that is not treated (`away`)
- $`b_{kq}`$: flow from one unit to another (`between`)
- $`o_k`$: flow from a unit out of the plant (`out`)
- $`u_k`$: flow through a unit (`through`)
- $`d_{kj} \le \max_i c_{ij}`$: amount of the contaminant for each unit of water before the treatment (`dirt`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{k \in K} \left( \beta_k u_k + \theta_k u_k^{0.7} \right) \\
\text{s.t.} \quad & \sum_{k \in K} x_{ik} + a_i = W_i && \forall i \in I \\
& u_k = \sum_{i \in I} x_{ik} + \sum_{q \in K} b_{qk} && \forall k \in K \\
& u_k = \sum_{q \in K} b_{kq} + o_k && \forall k \in K \\
& \sum_{i \in I} c_{ij} x_{ik} + \sum_{q \in K} (1 - r_{qj}) d_{qj} b_{qk} = d_{kj} u_k && \forall k \in K, j \in J \\
& \sum_{i \in I} c_{ij} a_i + \sum_{k \in K} (1 - r_{kj}) d_{kj} o_k \le T_j && \forall j \in J \\
& L_k y_k \le u_k \le U y_k && \forall k \in K
\end{aligned}
```

The constraints say, in order:

1. All water of a stream goes to the units or leaves the plant.
2. This is everything that flows into a unit.
3. All of it also flows out, to other units or out of the plant.
4. The contaminants before a unit come from the streams and from other units, which have removed a part of them.
5. The water that leaves the plant is clean enough.
6. Only a unit that is built has a flow, and it needs a least flow.

A unit can also send water back to itself. This can help a unit to reach its least flow.

## Run it

```bash
uv run python minlplib/water_treatment_network_design/gamspy_model.py
```

The model fits the demo license. The numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

SBB, GAMSPy's default solver for this model, found this solution. The model is not convex, so SBB can't prove that it is the best. But MINLPLib lists a lower bound that is equal to the reference, so our solution is the global optimum.

From some start values, SBB stops at a cost of 349,524.68. So the code starts from three different values and keeps the best solution.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `watertreatnd_flow` | 90 | 49 | 348,337.05 | 348,337.04 [1] | Published |

Only two of the five units are built. The first one treats most of the water, and the fourth one only gets its least flow of 3. No water leaves the plant right after the fourth unit, because it goes to the first unit afterwards. The code adds a very small number to the flow in the cost, because the power has no slope at 0. This makes our cost 0.004 larger.

The reference value of `watertreatnd_conc` is 348,336.76. It is a bit smaller, because its file has the rounded concentrations 1.33333 and 0.66666 instead of 4/3 and 2/3.

## Source

- **Problem and data:** Ruiz and Grossmann [2]. The numbers are from their file `flowbased.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.

References:

1. MINLPLib, instances [`watertreatnd_flow`](https://www.minlplib.org/watertreatnd_flow.html) and [`watertreatnd_conc`](https://www.minlplib.org/watertreatnd_conc.html).
2. J. Ruiz and I. E. Grossmann, "Water Treatment Network Design", [minlp.org, problem 24](https://www.minlp.org/library/problem/index.php?i=24) (2009).
