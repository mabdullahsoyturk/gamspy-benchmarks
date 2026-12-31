# Pooling with emission limits

A refinery mixes feeds to gasoline. Some feeds first flow through pools, others go directly into the products. The qualities of a product follow from its mix. The law limits the emissions of cars with this gasoline. The emissions follow from the qualities with long formulas of the EPA, the agency for the environment in the USA. Choose the flows with the largest profit.

These are the instances `pooling_epa1` and `pooling_epa3` of MINLPLib [1].

## Formulation

**Sets**

- $`I, L, J`$: feeds, pools and products
- $`(i, l)`$ and $`(i, j)`$: pipes from a feed to a pool and to a product. Each pool has pipes to all products.
- $`K`$: qualities: oxygen, sulfur, vapor pressure (`rvp`), share that evaporates at 200 °F and at 300 °F (`e200`, `e300`), aromatics, benzene, olefins, and three compounds with oxygen (MTBE, ETBE, ethanol)
- $`P`$: pollutants: organic compounds (`voc`), NOx, and four toxic ones $`P^T`$ (benzene, formaldehyde, acetaldehyde, butadiene)
- $`E`$: types of cars (normal and higher emitters)
- $`F`$: factors in the formulas (`factor`), see below

**Parameters**

- $`c_i, A^{\min}_i, A^{\max}_i`$: cost, least and most amount of a feed
- $`d_j, D^{\min}_j, D^{\max}_j`$: price, least and most amount of a product
- $`S_l`$: size of a pool
- $`C_{ik}`$: quality of a feed, and $`u^{\min}_{jk}, u^{\max}_{jk}`$: limits for a product
- $`\beta_{pfe}`$: coefficients, $`B_p`$: emissions of the base fuel in mg/mile, $`\omega_{pe}`$: shares of both types of cars
- $`M_{\text{voc}}, M_{\text{nox}}, M_{\text{toxic}}`$: most emissions

**Variables**

- $`q_{il} \ge 0`$: share of a feed in a pool (`share`)
- $`y_{lj} \ge 0`$: flow from a pool to a product (`flow`)
- $`z_{ij} \ge 0`$: flow from a feed to a product (`direct`)
- $`o_j`$: amount of a product (`amount`)
- $`u_{jk}`$: quality of a product (`quality`)
- $`v_{jf}`$: value of a factor (`level`)
- $`e_{jp} \ge 0`$: emission in mg/mile (`emission`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_j d_j o_j - \sum_i c_i a_i, \qquad a_i = \sum_{l,j} q_{il} y_{lj} + \sum_j z_{ij} \\
\text{s.t.} \quad & \sum_i q_{il} = 1, \quad \sum_j y_{lj} \le S_l && \forall l \in L \\
& A^{\min}_i \le a_i \le A^{\max}_i && \forall i \in I \\
& o_j = \sum_l y_{lj} + \sum_i z_{ij}, \quad D^{\min}_j \le o_j \le D^{\max}_j && \forall j \in J \\
& o_j\, u_{jk}^{n_k} = \sum_{i,l} C_{ik}^{n_k} q_{il} y_{lj} + \sum_i C_{ik}^{n_k} z_{ij}, \quad u^{\min}_{jk} \le u_{jk} \le u^{\max}_{jk} && \forall j \in J, k \in K \\
& v_{jf} = \phi_f(u_j) && \forall j \in J, f \in F \\
& e_{jp} = B_p \sum_{e \in E} \omega_{pe} \exp \Big( \sum_{f \in F} \beta_{pfe} v_{jf} \Big) (1 + X_{jpe}) && \forall j \in J, p \in P \\
& e_{j,\text{voc}} + 1000\, (1.2269 - 0.3534\, r_j + 0.0318\, r_j^2) \le M_{\text{voc}} && \forall j \in J \\
& e_{j,\text{nox}} \le M_{\text{nox}} && \forall j \in J \\
& \sum_{p \in P^T} e_{jp} + 0.003355\, e_{j,\text{voc}} + N_j \le M_{\text{toxic}} && \forall j \in J
\end{aligned}
```

- The exponent $`n_k`$ is 1.25 for the vapor pressure and 1 for all other qualities. $`r_j`$ is the vapor pressure of the product.
- **Factors $`\phi_f`$:** The formulas are only right inside a range of each quality. Outside, they use the value at the end of the range. So a factor is a quality, a quality that is clipped to a range, the square of such a value, or a product of two. For example, the NOx formula uses the sulfur clipped to [10, 450]. The end of the range of `e300` for `voc` depends on the aromatics.
- **Slopes $`X_{jpe}`$:** Outside of some ranges, the emissions follow the slope at the end of the range. For the example, $`X`$ has the terms $`\sigma(10) \min(0, u - 10)`$ and $`\sigma(450) \max(0, u - 450)`$. Here $`\sigma(x)`$ is the derivative of the exponent for the sulfur content $`x`$. $`X`$ is 0 for the toxic pollutants.
- **Evaporated benzene $`N_j`$:** a polynomial of the benzene, the vapor pressure and the MTBE of the product.

All factors, slopes and polynomials are in the file `gamspy_model.py`, and the coefficients are in [coefficients.csv](data/coefficients.csv).

The source describes the ranges with 15 binary variables for each product. Our model uses `Min` and `Max` instead, so it is much smaller. CONOPT solves it directly, but it only finds local solutions. The code takes the best result from 20 random start values.

## Run it

```bash
uv run python minlplib/emission_pooling/gamspy_model.py         # epa1
uv run python minlplib/emission_pooling/gamspy_model.py epa3
```

Both fit the demo license. The numbers are in the folder [data](data), so there is no `instances.csv`.

## Results

| Instance | Feeds | Pools | Products | Variables | Constraints | Profit | Published value |
|---|---|---|---|---|---|---|---|
| `epa1` | 7 | 1 | 2 | 98 | 98 | 279.41 | 280.81 [1] [2] |
| `epa3` | 14 | 5 | 10 | 524 | 467 | 14,902.97 | 14,965.26 [1] |

The files minimize the cost, so the published values are negative there.

**The published values are too high, because the source forgets a constraint.** Its equation `eq_RVP` says that the vapor pressure in the formula for evaporated compounds is the vapor pressure of the product. But no `Model` statement has this equation. So the solver can choose any pressure for this formula, and the limit for `voc` is too weak. In the best solution of MINLPLib for `epa1`, the first product has a pressure of 7.82, but the formula uses 7.05.

If we make the same mistake, we get exactly the published values. A test checks this for both instances.

There are four more differences between the source, the regulation and our model. They don't change the results.

- For benzene from normal emitters, the source uses `e300` with the coefficient -0.003376. The regulation [3] uses `e200` there, and so do we. A test shows that our formulas give the base emissions for the base fuel of the EPA. With `e300`, benzene is 6% too low.
- For butadiene from higher emitters, the regulation has the coefficient -0.008058 for `e300`, and the source has -0.008052. Here we use the number of the source.
- The file uses the sulfur content without clipping in the NOx formula. The paper and the regulation clip it to [10, 450], and so do we.
- The EPA has one more case, for more than 37% aromatics with an `e300` above 94%. We leave it out, because no mix of the feeds gets there. A test checks this.

`pooling_epa2` isn't included. It has the same structure.

## Source

- **Problem and data:** Misener, Gounaris and Floudas [2]. The numbers are from their files `EPA_pooling.gms`, `EPA_pooling_TC1.inc` and `EPA_pooling_TC3.inc`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.

References:

1. MINLPLib, instances [`pooling_epa1`](https://www.minlplib.org/pooling_epa1.html) and [`pooling_epa3`](https://www.minlplib.org/pooling_epa3.html).
2. R. Misener, C. E. Gounaris and C. A. Floudas, "Extended Pooling Problem with the Summer Time (EPA) Complex Emissions Constraints", [minlp.org, problem 82](https://www.minlp.org/library/problem/index.php?i=82) (2010).
3. [40 CFR 80.45](https://www.govinfo.gov/content/pkg/CFR-2012-title40-vol17/xml/CFR-2012-title40-vol17-sec80-45.xml), "Complex emissions model", Code of Federal Regulations (2012).
