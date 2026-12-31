# Homogeneous azeotropes

When a mixture of liquids boils, the vapor usually has another composition than the liquid. This is how distillation separates liquids. In an azeotrope, both compositions are the same, so distillation can't separate it. Find all azeotropes of acetone, methyl acetate and methanol, with their boiling points.

This is the instance `ex14_2_1` of MINLPLib [1].

## Formulation

**Set**

- $`i \in I`$: components ($`j`$ and $`q`$ are also components)

**Parameters**

- $`A_i, B_i, C_i`$: numbers for the vapor pressure of the pure component (`antoine` in the code)
- $`\Lambda_{ij}`$: how the molecules of two components act on each other in the liquid (`wilson`)
- $`P = 760`$: pressure in mmHg (`data.pressure`)

**Variables**

- $`x_i`$: mole fraction of the component, in the liquid and in the vapor (`x`)
- $`T`$: boiling point in degrees Celsius (`temperature`)
- $`e \ge 0`$: largest error of the equilibrium (`error`)

**Model**

```math
\begin{aligned}
\min \quad & e \\
\text{s.t.} \quad & -e \le \ln \gamma_i + \ln(10) \left( A_i - \frac{B_i}{T + C_i} \right) - \ln P \le e && \forall i \in I \\
& \sum_{i \in I} x_i = 1 \\
& 10^{-6} \le x_i \le 1 && \forall i \in I \\
& 20 \le T \le 80
\end{aligned}
```

with the Wilson equation

```math
\ln \gamma_i = 1 - \ln \sum_{j \in I} \Lambda_{ij} x_j - \sum_{j \in I} \frac{\Lambda_{ji} x_j}{\sum_{q \in I} \Lambda_{jq} x_q}
```

The first constraint is the equilibrium of each component. The part with $`A_i`$, $`B_i`$ and $`C_i`$ is the vapor pressure of the pure liquid (Antoine equation), and $`\gamma_i`$ says how much more easily a component leaves the mixture than an ideal one. Their product is the pressure of the component in the vapor, divided by its fraction. In an azeotrope, this is the pressure around the liquid.

The model has a solution with $`e = 0`$ for each azeotrope, and one solve only finds one of them. So the code solves the model several times, from different starts. It also does this for each pair of components, because two components can have an azeotrope without the third one.

## Run it

```bash
uv run python minlplib/homogeneous_azeotropes/gamspy_model.py
```

It fits the demo license. There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

The solver is CONOPT, GAMSPy's default for this model.

| Instance | Variables | Constraints | Error | Reference value | Type |
|---|---|---|---|---|---|
| `ex14_2_1` | 5 | 7 | 0 | 0 [1] | Published |

These are the azeotropes:

| Acetone | Methyl acetate | Methanol | Boiling point (°C) |
|---|---|---|---|
| 53.2% | 46.8% | - | 55.67 |
| 74.8% | - | 25.2% | 54.51 |
| - | 67.7% | 32.3% | 54.36 |
| 27.2% | 46.5% | 26.2% | 54.25 |

An error of 0 can't be improved, but it doesn't prove that there are no other azeotropes. For the pairs, a test follows the boiling point over all compositions, and each pair has only one azeotrope. For all three components, Newton's method from more than 2,000 other starts found no other one. The source gives nearly the same point as a start: 27.2%, 46.5%, 25.3% and 54.254 °C.

MINLPLib has more instances of this problem with other liquids and equations, such as `ex14_2_7` with the UNIQUAC equation. We only include the Wilson equation.

## Source

- **Problem and data:** the test problem [`ex14.2.1`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter14/ex14.2.1.gms) of the handbook [2], in the Internet Archive. It states no license. Only the numbers are used here, and the model is written from the problem definition. We had no access to the handbook, so the problem definition is the description and the equations in this file.

References:

1. MINLPLib, instance [`ex14_2_1`](https://www.minlplib.org/ex14_2_1.html).
2. C. A. Floudas and others, *Handbook of Test Problems in Local and Global Optimization*, Kluwer (1999).
