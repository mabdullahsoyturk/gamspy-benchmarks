# Pooling

A refinery buys raw materials with different qualities, for example with different amounts of sulfur. Some go into tanks first, the pools, where they mix. The content of the pools and some raw materials are then blended into products. Each product has limits for its qualities. Find the plan with the highest profit.

This is the problem of the `pooling` instances of MINLPLib [1]. The 14 cases here are a collection by Tawarmalani and Sahinidis [2], with examples from six earlier papers.

## Formulation

**Sets**

- $`i \in I`$: raw materials
- $`p \in P`$: pools
- $`j \in J`$: products
- $`k \in K`$: qualities
- $`A`$: links from a material to a pool (`into_pool` in the code), $`B`$: links from a pool to a product (`from_pool`), and $`C`$: links from a material straight to a product (`direct`)

**Parameters**

- $`c_i`$ and $`e_j`$: prices of a material and a product (`material_price` and `product_price`)
- $`M_i`$: largest amount of a material (`available`)
- $`\underline{D}_j, \overline{D}_j`$: least and most amount of a product (`least` and `demand`)
- $`S_p`$: size of a pool (`size`)
- $`q_{ik}`$: quality of a material (`quality`)
- $`\underline{q}_{jk}, \overline{q}_{jk}`$: limits for the quality of a product (`lowest` and `highest`)
- $`U_{pj}, W_{ij}`$: largest amount on a link (`pool_limit` and `direct_limit`)

**Variables**

- $`x_{ip} \in [0, 1]`$: part of the pool that is material $`i`$ (`share`)
- $`0 \le y_{pj} \le U_{pj}`$: amount from the pool to the product (`flow`)
- $`0 \le z_{ij} \le W_{ij}`$: amount from the material straight to the product (`straight`)

**Model**

The amount of material $`i`$ that reaches product $`j`$ through pool $`p`$ is $`x_{ip} y_{pj}`$, and the amount of product $`j`$ is $`a_j = \sum_{p : (p, j) \in B} y_{pj} + \sum_{i : (i, j) \in C} z_{ij}`$.

```math
\begin{aligned}
\max \quad & \sum_{(i, p) \in A} \sum_{j : (p, j) \in B} (e_j - c_i) \, x_{ip} y_{pj} + \sum_{(i, j) \in C} (e_j - c_i) \, z_{ij} \\
\text{s.t.} \quad & \sum_{i : (i, p) \in A} x_{ip} = 1 && \forall p \in P \\
& \sum_{p : (i, p) \in A} \sum_{j : (p, j) \in B} x_{ip} y_{pj} + \sum_{j : (i, j) \in C} z_{ij} \le M_i && \forall i \in I \\
& \sum_{j : (p, j) \in B} y_{pj} \le S_p && \forall p \in P \\
& \underline{D}_j \le a_j \le \overline{D}_j && \forall j \in J \\
& \underline{q}_{jk} a_j \le \sum_{(i, p) \in A : (p, j) \in B} q_{ik} x_{ip} y_{pj} + \sum_{i : (i, j) \in C} q_{ik} z_{ij} \le \overline{q}_{jk} a_j && \forall j \in J, k \in K
\end{aligned}
```

The objective is the price of the products minus the price of the materials. The constraints say, in order:

1. The parts of a pool add up to 1.
2. There is enough of each material.
3. The content of a pool fits into it.
4. The amount of each product is within its limits.
5. The qualities of each product are within their limits. A quality of a mix is the average of what is in it.

The products $`x_{ip} y_{pj}`$ make the model nonconvex. They can't be avoided: everything that leaves a pool has the same mix.

**Several starts**

A local solver easily gets stuck in a poor plan. The code therefore tries 100 starts. Each one fills every pool with a single random material. The problem is linear then, and its solution is the start for the full model.

## Run it

```bash
uv run python minlplib/pooling/gamspy_model.py          # haverly1
uv run python minlplib/pooling/gamspy_model.py adhya4
```

All instances fit the demo license. Their numbers are in the folder [data](data), so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, reached the best known profit for all 14 instances. The last column shows how many of the first 60 starts reached it on our machine. From a few starts, the solver failed or found no optimum.

| Instance | Materials | Pools | Products | Qualities | Variables | Constraints | Profit | Reference value | Type | Starts |
|---|---|---|---|---|---|---|---|---|---|---|
| `haverly1` | 3 | 1 | 2 | 1 | 6 | 9 | 400 | 400 [1] | Published | 34 |
| `haverly2` | 3 | 1 | 2 | 1 | 6 | 9 | 600 | 600 [1] | Published | 26 |
| `haverly3` | 3 | 1 | 2 | 1 | 6 | 9 | 750 | 750 [1] | Published | 34 |
| `foulds2` | 6 | 2 | 4 | 1 | 20 | 18 | 1,100 | 1,100 [1] | Published | 15 |
| `foulds3` | 32 | 8 | 16 | 1 | 160 | 80 | 8 | 8 [1] | Published | 19 |
| `foulds4` | 11 | 8 | 16 | 1 | 160 | 59 | 8 | 8 [1] | Published | 12 |
| `foulds5` | 11 | 8 | 16 | 1 | 160 | 59 | 8 | 8 [1] | Published | 30 |
| `bental4` | 4 | 1 | 2 | 1 | 7 | 10 | 450 | 450 [1] | Published | 41 |
| `bental5` | 13 | 3 | 5 | 2 | 32 | 34 | 3,500 | 3,500 [1] | Published | 29 |
| `rt2` | 3 | 2 | 3 | 4 | 16 | 34 | 4,391.83 | 4,391.83 [1] | Published | 30 |
| `adhya1` | 5 | 2 | 4 | 4 | 13 | 29 | 549.80 | 549.80 [1] | Published | 16 |
| `adhya2` | 5 | 2 | 4 | 6 | 13 | 37 | 549.80 | 549.80 [1] | Published | 16 |
| `adhya3` | 8 | 3 | 4 | 6 | 20 | 42 | 561.04 | 561.04 [1] | Published | 1 |
| `adhya4` | 8 | 2 | 5 | 4 | 18 | 37 | 877.65 | 877.65 [1] | Published | 3 |

The source says that these are global optima, and MINLPLib has bounds that are equal to them. It has the same problems, for example as `pooling_haverly1pq`, and minimizes the cost, so its values are negative.

`haverly1` shows why this problem is hard. The best plan makes only the better product. It puts only the good material C2 into the pool and blends it with C3. With a pool of the cheap material C1 instead, the best plan makes only the other product and has a profit of 100. Every small change makes this plan worse, so a local solver stays there.

## Source

- **Problem:** Tawarmalani and Sahinidis [2]. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library. The first three instances are from Haverly [3, 4], and the others are from Foulds, Haugland and Jörnsten [5], Ben-Tal, Eiger and Gershovitz [6], Audet and others [7], and Adhya, Tawarmalani and Sahinidis [8].
- **Data:** the model [`pool`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_pool.html) in the GAMS Model Library, provided by M. Tawarmalani, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, for example instance [`pooling_haverly1pq`](https://www.minlplib.org/pooling_haverly1pq.html).
2. M. Tawarmalani and N. V. Sahinidis, *Convexification and Global Optimization in Continuous and Mixed-Integer Nonlinear Programming*, Kluwer (2002). The source also names their paper "Convexification and Global Optimization of the Pooling Problem", *Mathematical Programming* (submitted in 2002).
3. C. A. Haverly, "Studies of the Behavior of Recursion for the Pooling Problem", *ACM SIGMAP Bulletin* 25 (1978), pages 19-28.
4. C. A. Haverly, "Behaviour of Recursion Model: More Studies", *ACM SIGMAP Bulletin* 26 (1979), pages 22-28.
5. L. R. Foulds, D. Haugland and K. Jörnsten, "A Bilinear Approach to the Pooling Problem", *Optimization* 24 (1992), pages 165-180.
6. A. Ben-Tal, G. Eiger and V. Gershovitz, "Global Minimization by Reducing the Duality Gap", *Mathematical Programming* 63 (1994), pages 193-212.
7. C. Audet, J. Brimberg, P. Hansen and N. Mladenović, "Pooling Problem: Alternate Formulations and Solution Methods", *Les Cahiers du GERAD* G-2000-23 (2000).
8. N. Adhya, M. Tawarmalani and N. V. Sahinidis, "A Lagrangian Approach to the Pooling Problem", *Industrial and Engineering Chemistry Research* 38 (1999), pages 1956-1972.
