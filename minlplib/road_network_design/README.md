# Road network design

Traffic has to get from place to place on a network of roads. Choose the capacity of each road and the routes of the traffic, so that the total cost of building and traveling is as low as possible. A road with more capacity costs more, but the traffic on it is faster.

This is the instance `steenbrf` of MINLPLib [1], which is the problem `STEENBRF` of the CUTEst collection [2]. It is from a book by Steenbrink [3].

## Formulation

**Sets**

- $`I`$: places
- $`A \subseteq I \times I`$: directions of the roads (`road` in the code). Each road has two.
- $`k \in K`$: trips. A trip is all traffic from one place to another.

**Parameters**

- $`\ell_{ij}`$: length of a road (`length`)
- $`f_{ij}`$: part of the usual cost of capacity (`share`). It is 0.5 for one road and 1 for the others.
- $`o_{ki}`$ and $`d_{ki}`$: traffic of a trip that starts or ends at a place (`start` and `end`)
- $`\alpha`$: cost of a road with length and capacity 1 (`data.investment`)
- $`\beta`$: cost of traffic on an empty road with length 1 (`data.travel`)
- $`\gamma`$: extra cost if the traffic is as large as the capacity (`data.congestion`)
- $`\underline{c}`$: least capacity (`data.least_capacity`)

**Variables**

- $`x_{kij} \ge 0`$: traffic of a trip on a road (`traffic`)
- $`c_{ij} \ge \underline{c}`$: capacity of a road in this direction (`capacity`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i,j) \in A} \ell_{ij} \left( \alpha f_{ij} \sqrt{c_{ij}} + \beta X_{ij} + \gamma \frac{X_{ij}^3}{c_{ij}^2} \right) \quad \text{with } X_{ij} = \sum_{k \in K} x_{kij} \\
\text{s.t.} \quad & \sum_{(j,i) \in A} x_{kji} + o_{ki} = \sum_{(i,j) \in A} x_{kij} + d_{ki} && \forall k \in K,\ i \in I
\end{aligned}
```

The objective adds the costs of building, traveling and congestion. The constraint says that traffic that arrives at a place or starts there also leaves it or ends there.

**Start**

The model has many local optima, because one large road is cheaper than two small ones. From the default start, the solver stops with an error, and from the start of the CUTEst file, it ends at a cost of about 9,929. The code first solves a linear model that only has the travel costs, so all trips take the shortest routes. The full model starts from there. For a given traffic, the best capacity follows from a formula:

```math
c_{ij} = \max \left\{ \underline{c},\ \left( \frac{4 \gamma}{\alpha f_{ij}} X_{ij}^3 \right)^{2/5} \right\}
```

## Run it

```bash
uv run python minlplib/road_network_design/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `steenbrf` | 468 | 108 | 8,991.85 | 8,991.23 to 8,991.85 | Bounded |

The upper end of the range is the cost if all trips take the shortest routes, without the model. For the lower end, we tried all useful combinations of routes and ignored the least capacity. Without it, the cost is concave in the traffic, so it is best not to split a trip. No solution can therefore be more than 0.01 % better than ours.

**The value on MINLPLib**

MINLPLib lists 282.6796 [1]. It took the problem from an AMPL version of the CUTEst file, which has two mistakes:

- Only two of the twelve trips cost anything.
- Some parentheses are missing, so the congestion isn't the third power of the traffic.

With both mistakes, we get 282.6796 as well. Our model has neither of them, so the two values can't be compared.

## Source

- **Problem:** Steenbrink [3], page 124. We had no access to it, so the problem definition is the CUTEst file.
- **Data:** [`STEENBRF.SIF`](https://raw.githubusercontent.com/ralna/SIF/master/STEENBRF.SIF) of CUTEst, which has a [BSD-style license](DATA_LICENSE). It says that the book doesn't give the values of $`\alpha`$, $`\beta`$ and $`\gamma`$. The file sets each one to 0.01. The author of the file also added the least capacity of 0.01, because the cost of an empty road without capacity isn't defined.

References:

1. MINLPLib, instance [`steenbrf`](https://www.minlplib.org/steenbrf.html).
2. N. I. M. Gould, D. Orban and Ph. L. Toint, "CUTEst: a Constrained and Unconstrained Testing Environment with safe threads for mathematical optimization", *Computational Optimization and Applications* 60, 3 (2015), pages 545-557.
3. P. A. Steenbrink, *Optimization of Transport Networks*, Wiley (1974).
