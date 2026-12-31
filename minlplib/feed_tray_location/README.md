# Feed tray location in a distillation column

A distillation column separates a boiling mixture of benzene and toluene. At the bottom, a reboiler makes vapor, which rises through seven trays. At the top, a condenser turns it into liquid. A part of this liquid is the top product, and the rest flows back down as reflux. Benzene boils more easily, so the vapor has more and more of it on its way up. Choose the tray where the feed enters and how the column is run, so that there is much top product with at least 95 % benzene, but little reflux.

This is the instance `feedtray` of MINLPLib [1]. The problem is from a paper by Viswanathan and Grossmann [2] and a collection of models by Morari and Grossmann [3].

## Formulation

**Sets**

- $`i \in I = \{1, \ldots, 9\}`$: stages from bottom to top. Stage 1 is the reboiler and stage 9 the condenser. The trays between them are $`T = \{2, \ldots, 8\}`$ (`tray` in the code).
- $`j \in J`$: benzene and toluene

**Parameters**

- $`F = 100`$: amount of the feed
- $`z_j`$: part of the component in the feed (`feed_share`)
- $`p_i`$: pressure on a stage (`pressure`). It falls evenly from the lowest to the highest tray.

**Physical properties**

These functions of the temperature $`t`$ use constants from the source:

- $`P_j(t)`$: vapor pressure, from the Wagner equation (`log_vapor_pressure` is its logarithm). With the critical temperature $`t^c_j`$, the critical pressure $`p^c_j`$ and $`\theta = 1 - t / t^c_j`$, it is

  ```math
  \ln P_j(t) = \ln p^c_j + \frac{t^c_j}{t} \left( a_j \theta + b_j \theta^{1.5} + c_j \theta^3 + d_j \theta^6 \right)
  ```

- $`H_j(t)`$: heat in a kmol of vapor (`vapor_enthalpy`). It is the integral of the heat capacity, a polynomial, starting at 355 K.
- $`h_j(t) = H_j(t) - R t^2 \, \frac{\mathrm{d}}{\mathrm{d}t} \ln P_j(t)`$: heat in a kmol of liquid, where $`R`$ is the gas constant. By the law of Clausius and Clapeyron, the second term is the heat that turns the liquid into vapor (`vaporization_heat`).
- $`h^F`$: heat in a kmol of the feed, which is liquid with a temperature of 363.368 K (`feed_heat`)

**Variables**

- $`x_{ij}, y_{ij} \in [0, 1]`$: part of the component in the liquid and the vapor (`x` and `y`)
- $`l_i, v_i \ge 0`$: liquid that flows down and vapor that rises from the stage (`liquid` and `vapor`), with $`v_9 = 0`$
- $`t_i \in [345, 390]`$: temperature (`temperature`)
- $`f_i \ge 0`$: feed that enters on the tray (`feed`)
- $`u_i \in \{0, 1\}`$: 1 if the feed enters there (`use`)
- $`r \in [0.1, 0.95]`$: reflux ratio, the reflux for each kmol of top product (`reflux`)
- $`D \in [50, 80]`$ and $`B \in [20, 50]`$: amounts of the top and the bottom product (`top_product` and `bottom_product`)

The heat in the vapor and the liquid, $`\sum_j y_{ij} H_j(t_i)`$ and $`\sum_j x_{ij} h_j(t_i)`$, are variables in the code (`hot` and `cold`).

**Model**

```math
\begin{aligned}
\max \quad & D - 50 r \\
\text{s.t.} \quad & p_i y_{ij} = P_j(t_i) \, x_{ij} && \forall i \in I, j \in J \\
& \sum_{j \in J} y_{ij} = \sum_{j \in J} x_{ij} && \forall i \in I \\
& l_i x_{ij} + v_i y_{ij} = l_{i+1} x_{i+1,j} + v_{i-1} y_{i-1,j} + z_j f_i && \forall i \in I \setminus \{9\}, j \in J \\
& l_i + v_i = l_{i+1} + v_{i-1} + f_i && \forall i \in I \setminus \{9\} \\
& \left( l_9 + D \right) x_{9j} = v_8 y_{8j} && \forall j \in J \\
& l_9 + D = v_8, \quad l_9 = r D, \quad l_1 = B \\
& \sum_{j \in J} \left( l_i x_{ij} h_j(t_i) + v_i y_{ij} H_j(t_i) \right) = \\
& \qquad \sum_{j \in J} \left( l_{i+1} x_{i+1,j} h_j(t_{i+1}) + v_{i-1} y_{i-1,j} H_j(t_{i-1}) \right) + h^F f_i && \forall i \in T \\
& \sum_{i \in T} f_i = F, \quad \sum_{i \in T} u_i = 1 \\
& f_i \le F u_i && \forall i \in T \\
& x_{9,\text{benzene}} \ge 0.95
\end{aligned}
```

For the reboiler, $`v_0`$ and $`f_1`$ are 0.

The objective is the one of the source: a reflux ratio of 1 is worth 50 kmol of top product. The constraints say, in order:

1. The vapor and the liquid on a stage are in balance.
2. Their parts have the same sum, which decides the temperature.
3. Each component that enters a stage also leaves it.
4. The same holds for the whole amount.
5. The condenser only turns vapor into liquid.
6. The liquid from the condenser is divided, and the liquid that is left in the reboiler is the bottom product.
7. The heat that enters a tray also leaves it. Only the reboiler and the condenser add or remove heat.
8. The whole feed enters, and on one tray.
9. It doesn't enter on any other tray.
10. The top product is pure enough.

The model is nonconvex. SBB only looks for local optima, so it needs a good start. The code starts with a temperature that falls evenly from bottom to top, more benzene at the top, and a part of the feed on each tray. The numbers for this start are from the source.

**Difference from the source**

The source also limits the heat in a kmol of vapor and liquid. We leave these limits out. The best known solution satisfies them.

## Run it

```bash
uv run python minlplib/feed_tray_location/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

SBB, GAMSPy's default solver for this model, found a solution but can't prove that it is optimal.

| Instance | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| `feedtray` | 98 | 90 | 13.4060 | 13.4060 [1] | Published |

MINLPLib minimizes the negative of this objective, so its value is -13.4060. The best bound on the page of the instance only shows that no solution is better than 21.3.

The feed enters on stage 4, the third tray from the bottom. The column makes 59.5 kmol of top product with a reflux ratio of 0.921. We also solved the model with the feed fixed to each of the trays. The next stage, 5, gives 13.25, and stage 3 gives 8.48. For the others, the solver found no solution.

MINLPLib also has `feedtray2`, a simpler model of another column. Its best value is 0, a column without reflux. We only include `feedtray`.

## Source

- **Problem:** Viswanathan and Grossmann [2]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`feedtray`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_feedtray.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. It takes the constants of benzene and toluene from a book by Reid, Prausnitz and Poling [4]. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`feedtray`](https://www.minlplib.org/feedtray.html).
2. J. Viswanathan and I. E. Grossmann, "A Combined Penalty Function and Outer-Approximation Method for MINLP Optimization", *Computers and Chemical Engineering* 14, 7 (1990), pages 769-782.
3. M. Morari and I. E. Grossmann (eds.), *Chemical Engineering Optimization Models with GAMS*, CACHE Corporation (1991).
4. R. C. Reid, J. M. Prausnitz and B. E. Poling, *The Properties of Gases and Liquids*, 4th edition, McGraw-Hill (1987).
