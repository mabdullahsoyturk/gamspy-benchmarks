# Product positioning

A company wants to sell a new product. Each customer knows what the ideal product looks like and buys the one that is closest to it. Choose the features of the new product, so that it wins as many valuable customers as possible at a low cost.

This is the instance `ex4` of MINLPLib [1]. The problem is from a paper by Duran and Grossmann [2].

## Formulation

**Sets**

- $`i \in I`$: customers
- $`j \in J`$: products on sale
- $`k \in K`$: features of a product
- $`r \in R`$: limits on sums of features

**Parameters**

- $`c_i`$: revenue from a customer (`revenue` in the code)
- $`z_{ik}`$: what the customer wants (`ideal`)
- $`w_{ik}`$: how much the feature matters to the customer (`weight`)
- $`d_{jk}`$: features of the products on sale (`existing`)
- $`l_k, u_k`$: limits of a feature (`lower` and `upper`)
- $`p_k, q_k`$: cost of a feature and of its square (`cost` and `square_cost`). A cost can be negative.
- $`a_{rk}, b_r`$: factors and right-hand side of a limit (`factor` and `most`)
- $`D_i = \min_{j \in J} \sum_{k \in K} w_{ik} (d_{jk} - z_{ik})^2`$: distance to the closest product on sale (`best`)
- $`M_i = \sum_{k \in K} w_{ik} \max(z_{ik} - l_k, u_k - z_{ik})^2`$: largest distance that the new product can have (`worst`)

**Variables**

- $`x_k`$: features of the new product (`feature`)
- $`y_i \in \{0, 1\}`$: 1 if the customer buys the new product (`buy`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{i \in I} c_i y_i - \sum_{k \in K} \left( p_k x_k + q_k x_k^2 \right) \\
\text{s.t.} \quad & \sum_{k \in K} w_{ik} (x_k - z_{ik})^2 \le D_i + (M_i - D_i) (1 - y_i) && \forall i \in I \\
& \sum_{k \in K} a_{rk} x_k \le b_r && \forall r \in R \\
& l_k \le x_k \le u_k && \forall k \in K
\end{aligned}
```

The objective is the revenue minus the cost of the product. The first constraint says that a customer only buys the new product if it isn't farther away than the best one on sale. The second one limits which features fit together.

The constraints are convex, so a solver can prove that a solution is optimal.

The source has the distances $`D_i`$ as numbers. Here, they are calculated from the products on sale, which gives the same values. The source also uses 1,000 instead of $`M_i - D_i`$. For four customers, this is a little too small, but the best solution is the same.

## Run it

```bash
uv run python minlplib/product_positioning/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py) and in the folder [data](data).

## Results

The solver is CPLEX.

| Instance | Variables | Constraints | Profit | Reference value | Type |
|---|---|---|---|---|---|
| `ex4` | 30 | 30 | 8.06414 | 8.06414 [1] | Optimal |

MINLPLib minimizes the negative of the profit, so its value is -8.06414.

The best product wins 7 of the 25 customers.

## Source

- **Problem:** Duran and Grossmann [2]. We had no access to the paper, so the problem definition is the description in the MacMINLP collection.
- **Data:** the model [`optprloc`](https://www.mcs.anl.gov/~leyffer/MacMINLP/problems/optprloc.mod) in the MacMINLP collection by Sven Leyffer, which states no license. Only the numbers are used here.

References:

1. MINLPLib, instance [`ex4`](https://www.minlplib.org/ex4.html).
2. M. A. Duran and I. E. Grossmann, "An Outer-Approximation Algorithm for a Class of Mixed-Integer Nonlinear Programs", *Mathematical Programming* 36 (1986), pages 307-339.
