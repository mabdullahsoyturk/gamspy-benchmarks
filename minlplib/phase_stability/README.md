# Phase stability

Some liquids don't mix completely. Check if a mixture stays as it is or splits into two layers, without computing the layers. For this, imagine a tiny drop of a new phase in the mixture. If there is a composition that gives the drop less free energy than its molecules have in the mixture, the mixture splits.

These are the instances `ex6_1_2` and `ex6_1_4` of MINLPLib [1]:

- **`ex6_1_2`:** butyl acetate and water
- **`ex6_1_4`:** toluene, water and aniline

The problem in [phase_equilibrium](../phase_equilibrium/README.md) then finds the layers.

## Formulation

**Set**

- $`i \in I`$: components ($`j`$ and $`q`$ are also components)

**Parameters**

- $`\mu_i`$: chemical potential of the component in the mixture, which is the energy that a mole of it adds (`potential` in the code)
- $`\tau_{ij}`$, $`\alpha_{ij}`$: how the molecules of two components act on each other (`tau` and `data.alpha`)
- $`G_{ij} = e^{-\alpha_{ij} \tau_{ij}}`$ (`g`)

**Variables**

- $`x_i`$: mole fraction of the component in the new phase (`x`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} x_i \left( \ln x_i + \frac{\sum_{j \in I} \tau_{ji} G_{ji} x_j}{\sum_{q \in I} G_{qi} x_q} - \mu_i \right) \\
\text{s.t.} \quad & \sum_{i \in I} x_i = 1 \\
& 10^{-6} \le x_i \le 1 && \forall i \in I
\end{aligned}
```

The constraint says that the fractions add up to 1. The objective is the free energy of the new phase, minus the energy of the same molecules in the mixture. The fraction is the NRTL equation. All energies are divided by the gas constant and the temperature.

In a picture with the composition on one axis and the energy on the other, the chemical potentials are the plane that touches the energy curve at the mixture. So the objective is called the distance to the tangent plane. If it is negative somewhere, the mixture splits. If its minimum is 0, which it has at the mixture itself, the mixture is stable.

The model has local optima, and the mixture itself is a stationary point. So the code starts once near each pure component and keeps the best solution.

## Run it

```bash
uv run python minlplib/phase_stability/gamspy_model.py           # ex6_1_4
uv run python minlplib/phase_stability/gamspy_model.py ex6_1_2
```

Both fit the demo license. The numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, found local optima. MINLPLib lists lower bounds that are equal to these values, so they are global optima.

| Instance | Variables | Constraints | Distance | Reference value | Type |
|---|---|---|---|---|---|
| `ex6_1_2` | 2 | 1 | -0.0324638 | -0.0324638 [1] | Published |
| `ex6_1_4` | 3 | 1 | -0.294541 | -0.294541 [1] | Published |

Both distances are negative, so both mixtures split. The best drop is almost pure water in both cases (more than 99%).

MINLPLib has more variables, because each fraction of the NRTL equation has its own variable there. It also has more instances of this problem with other equations, such as `ex8_5_4` with an equation for gases under high pressure. We only include the NRTL equation, which is the simplest one.

## Source

- **Problem:** McDonald and Floudas [2] and chapter 6 of the handbook [3]. We had no access to them, so the problem definition is the description and the equations in the files below.
- **Data:** the test problems [`ex6.1.2`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter6/ex6.1.2.gms) and [`ex6.1.4`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter6/ex6.1.4.gms) of the handbook, in the Internet Archive. They state no license. Only the numbers are used here, and the model is written from the problem definition. The chemical potentials follow from the composition of the mixture, and a test checks them.

References:

1. MINLPLib, instances [`ex6_1_2`](https://www.minlplib.org/ex6_1_2.html) and [`ex6_1_4`](https://www.minlplib.org/ex6_1_4.html).
2. C. M. McDonald and C. A. Floudas, "Global Optimization for the Phase Stability Problem", *AIChE Journal* 41, 7 (1995), pages 1798-1814.
3. C. A. Floudas and others, *Handbook of Test Problems in Local and Global Optimization*, Kluwer (1999).
