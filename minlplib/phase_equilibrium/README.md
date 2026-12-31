# Phase equilibrium

Some liquids don't mix completely, such as water and oil. After a while, the mixture splits into two layers, and each layer has some of every component. Find how much of each component goes into each layer. In equilibrium, the mixture has the least free energy.

These are the instances `ex6_1_1` and `ex6_1_3` of MINLPLib [1]:

- **`ex6_1_1`:** butyl acetate and water
- **`ex6_1_3`:** toluene, water and aniline

The problem in [phase_stability](../phase_stability/README.md) checks if a mixture splits at all.

## Formulation

**Sets**

- $`i \in I`$: components ($`j`$ and $`q`$ are also components)
- $`k \in K`$: phases, which are the two layers

**Parameters**

- $`n_i`$: moles of the component in the mixture (`amount` in the code)
- $`\tau_{ij}`$, $`\alpha_{ij}`$: how the molecules of two components act on each other (`tau` and `data.alpha`)
- $`G_{ij} = e^{-\alpha_{ij} \tau_{ij}}`$ (`g`)

**Variables**

- $`x_{ik}`$: moles of the component in the phase (`x`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{k \in K} \sum_{i \in I} x_{ik} \left( \ln \frac{x_{ik}}{\sum_{j \in I} x_{jk}} + \frac{\sum_{j \in I} \tau_{ji} G_{ji} x_{jk}}{\sum_{q \in I} G_{qi} x_{qk}} \right) \\
\text{s.t.} \quad & \sum_{k \in K} x_{ik} = n_i && \forall i \in I \\
& 10^{-7} \le x_{ik} \le n_i && \forall i \in I, k \in K
\end{aligned}
```

The constraint says that everything is in one of the phases. The objective is the free energy of both phases, divided by the gas constant and the temperature. It has two parts:

1. The logarithm makes mixing attractive: molecules spread out if nothing stops them.
2. The fraction is the NRTL equation, which describes how much the different molecules dislike each other.

The energy of the pure liquids is left out, because it is the same for every split. The lower limit keeps the logarithms finite.

The model has local optima. If both phases have the same composition, the solver would stop there at once. So the code starts once for each component, with a second phase that is almost only this component, and keeps the best solution.

## Run it

```bash
uv run python minlplib/phase_equilibrium/gamspy_model.py           # ex6_1_3
uv run python minlplib/phase_equilibrium/gamspy_model.py ex6_1_1
```

Both fit the demo license. The numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, found local optima. MINLPLib lists lower bounds that are equal to these values, so they are global optima.

| Instance | Variables | Constraints | Free energy | Without a split | Reference value | Type |
|---|---|---|---|---|---|---|
| `ex6_1_1` | 4 | 2 | -0.0201983 | -0.0175775 | -0.0201983 [1] | Published |
| `ex6_1_3` | 6 | 3 | -0.352498 | -0.324349 | -0.352498 [1] | Published |

In both mixtures, one layer is almost pure water (more than 99%). The other layer has nearly all of the other components, and it still has water. In `ex6_1_1`, it has even more of the water than the first one.

MINLPLib has more variables, because each fraction of the NRTL equation has its own variable there. It also has more instances of this problem with other equations for the liquids, such as `ex6_2_10` with the UNIFAC equation. We only include the NRTL equation, which is the simplest one.

## Source

- **Problem:** McDonald and Floudas [2] and chapter 6 of the handbook [3]. We had no access to them, so the problem definition is the description and the equations in the files below.
- **Data:** the test problems [`ex6.1.1`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter6/ex6.1.1.gms) and [`ex6.1.3`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter6/ex6.1.3.gms) of the handbook, in the Internet Archive. They state no license. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instances [`ex6_1_1`](https://www.minlplib.org/ex6_1_1.html) and [`ex6_1_3`](https://www.minlplib.org/ex6_1_3.html).
2. C. M. McDonald and C. A. Floudas, "GLOPEQ: A New Computational Tool for the Phase and Chemical Equilibrium Problem", *Computers and Chemical Engineering* 21, 1 (1997), pages 1-23.
3. C. A. Floudas and others, *Handbook of Test Problems in Local and Global Optimization*, Kluwer (1999).
