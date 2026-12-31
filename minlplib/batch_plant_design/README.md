# Multiproduct batch plant design

A plant makes two chemical products in batches. Each batch goes through a mixer, a reactor and a centrifuge. A stage can have up to three equal units that work in parallel. Choose the number and the size of the units at each stage, so that everything is made in time at the lowest cost.

This is the instance `batchdes` of MINLPLib [1]. The problem is from a paper by Kocis and Grossmann [2] and a collection of models by Morari and Grossmann [3].

## Formulation

**Sets**

- $`p \in P`$: products
- $`s \in S`$: stages
- $`n \in N = \{1, 2, 3\}`$: possible numbers of units

**Parameters**

- $`D_p`$: kilograms to make (`demand` in the code)
- $`a_{ps}`$: liters that a unit needs for a kilogram of the product (`size_factor`). The source calls it kilograms per liter, but its equations use it as liters per kilogram.
- $`t_{ps}`$: hours that a batch takes (`hours`)
- $`c_s`$ and $`\gamma_s`$: cost factor, and how the cost grows with the volume (`cost` and `cost_exponent`)
- $`H`$: hours for the whole production (`horizon`)

**Variables**

- $`y_{sn} \in \{0, 1\}`$: 1 if the stage has $`n`$ units (`choose`)
- $`v_s`$: logarithm of the volume of a unit, from 250 to 2,500 liters (`log_volume`)
- $`b_p`$: logarithm of the kilograms in a batch (`log_batch`)
- $`\tau_p`$: logarithm of the hours between two batches (`log_cycle`)

**Model**

With $`u_s = \sum_{n \in N} y_{sn} \ln n`$, the logarithm of the number of units, the model is:

```math
\begin{aligned}
\min \quad & \sum_{s \in S} c_s \exp \left( u_s + \gamma_s v_s \right) \\
\text{s.t.} \quad & \sum_{n \in N} y_{sn} = 1 && \forall s \in S \\
& v_s \ge \ln a_{ps} + b_p && \forall p \in P, s \in S \\
& \tau_p \ge \ln t_{ps} - u_s && \forall p \in P, s \in S \\
& \sum_{p \in P} D_p \exp \left( \tau_p - b_p \right) \le H
\end{aligned}
```

The objective is the cost of all units. A unit with volume $`V`$ costs $`c_s V^{\gamma_s}`$, so a large one is cheaper than two small ones with the same total volume. The constraints say, in order:

1. Each stage has one, two or three units.
2. A batch fits into a unit of each stage.
3. The slowest stage decides how often a batch can start. With two units, a stage can start batches twice as often.
4. All batches are made in time.

**Why logarithms?**

Without them, the model multiplies volumes, numbers of units and batches, and is nonconvex. With them, products become sums, and only exponential functions remain. The model is then convex except for the binary variables, so SBB finds a global optimum. The idea is from Kocis and Grossmann [2], and the source uses it too.

## Run it

```bash
uv run python minlplib/batch_plant_design/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

SBB, GAMSPy's default solver for this model, solved it.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `batchdes` | 16 | 16 | 167,427.66 | 167,427.66 [1] | Published |

| Stage | Units | Volume (liters) |
|---|---|---|
| Mixer | 2 | 1,286 |
| Reactor | 2 | 1,929 |
| Centrifuge | 1 | 2,500 |

A batch of product A has 625 kg, and one can start every 10 hours. A batch of product B has 321 kg, and one can start every 6 hours.

MINLPLib has more instances of this kind, such as `batch`, with five products and six stages. Its data is in the [MacMINLP](https://www.mcs.anl.gov/~leyffer/MacMINLP/problems/batch.mod) collection. We only include `batchdes`.

## Source

- **Problem:** Kocis and Grossmann [2]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`batchdes`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_batchdes.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`batchdes`](https://www.minlplib.org/batchdes.html).
2. G. R. Kocis and I. E. Grossmann, "Global Optimization of Nonconvex Mixed-Integer Nonlinear Programming (MINLP) Problems in Process Synthesis", *Industrial and Engineering Chemistry Research* 27 (1988), pages 1407-1421.
3. M. Morari and I. E. Grossmann (eds.), *Chemical Engineering Optimization Models with GAMS*, CACHE Corporation (1991).
