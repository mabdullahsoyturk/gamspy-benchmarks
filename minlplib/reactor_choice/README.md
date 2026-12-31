# Reactor choice for a product portfolio

A chemical plant must make given amounts of many products every week. Each product is made in batches, and a batch fills a reactor. A large reactor needs fewer batches, but even a partly filled batch may then make too much of a small product. Decide which reactors to buy, how large they are and how many batches of each product they make, so that the reactors cost as little as possible.

These are the instances `kport20` [1] and `kport40` [2] of MINLPLib. The problem is from a paper by Kallrath [3].

## Formulation

**Sets**

- $`r \in R`$: reactors
- $`p \in P`$: products
- $`n \in N = \{1, \dots, \overline{n}\}`$: numbers of batches, where $`\overline{n} = 28`$ batches fit into a week (`most_batches` in the code)
- $`k \in K`$: points of the cost curve

**Parameters**

- $`\underline{V}_r, \overline{V}_r`$: smallest and largest volume of a reactor (`smallest` and `largest`)
- $`D_p`$: demand in a week (`demand`)
- $`\phi = 0.4`$: least part of the volume that a batch fills (`least_filling`)
- $`\sigma = 1`$: largest surplus as a part of the demand (`most_surplus`)
- $`c^{\text{fix}}`$: cost of a reactor in a week (`reactor_cost`)
- $`c^{\text{vol}}`$: cost of the volume in a week (`volume_cost`). A reactor with volume $`V`$ costs $`\sqrt{c^{\text{vol}} V}`$ in addition, so large reactors are cheaper for each cubic meter.
- $`v_{rk}`$: volume at point $`k`$ (`point`), evenly spaced from the smallest to the largest one

**Variables**

- $`b_r \in \{0, 1\}`$: 1 if the reactor is bought (`buy`)
- $`V_r \ge 0`$: volume of the reactor (`volume`), which is 0 if it isn't bought
- $`y_{rpn} \in \{0, 1\}`$: 1 if reactor $`r`$ makes $`n`$ batches of product $`p`$ (`run`)
- $`x_{rpn} \ge 0`$: volume of reactor $`r`$ if it makes $`n`$ batches of product $`p`$, otherwise 0 (`size`)
- $`\lambda_{rk} \ge 0`$: weight of point $`k`$ (`weight`). At most two neighboring weights can be positive, which is a special ordered set of type 2.

**From batches to linear constraints**

If a reactor makes $`n`$ batches, it makes between $`\phi n V_r`$ and $`n V_r`$ of the product, depending on how full they are. All reactors together must make at least $`D_p`$ and at most $`(1 + \sigma) D_p`$. This is possible exactly if full batches make enough and the least filled batches don't make too much. So the model doesn't need the filling of each batch.

The product $`n V_r`$ becomes linear with a binary variable for each number of batches.

**Model**

```math
\begin{aligned}
\min \quad & \sum_{r \in R} \left( c^{\text{fix}} b_r + \sum_{k \in K} \sqrt{c^{\text{vol}} v_{rk}} \, \lambda_{rk} \right) \\
\text{s.t.} \quad & \sum_{k \in K} \lambda_{rk} = b_r, \quad V_r = \sum_{k \in K} v_{rk} \lambda_{rk} && \forall r \in R \\
& \sum_{p \in P} \sum_{n \in N} n \, y_{rpn} \le \overline{n} b_r && \forall r \in R \\
& \sum_{n \in N} y_{rpn} \le b_r && \forall r \in R, p \in P \\
& \underline{V}_r y_{rpn} \le x_{rpn} \le \overline{V}_r y_{rpn} && \forall r \in R, p \in P, n \in N \\
& 0 \le V_r - \sum_{n \in N} x_{rpn} \le \overline{V}_r \left( b_r - \sum_{n \in N} y_{rpn} \right) && \forall r \in R, p \in P \\
& \sum_{r \in R} \sum_{n \in N} n \, x_{rpn} \ge D_p && \forall p \in P \\
& \phi \sum_{r \in R} \sum_{n \in N} n \, x_{rpn} \le (1 + \sigma) D_p && \forall p \in P
\end{aligned}
```

The constraints say, in order:

1. The volume and its cost lie between two neighboring points of the cost curve.
2. The batches fit into a week.
3. A reactor has at most one number of batches for each product.
4. and 5. $`x_{rpn}`$ is the volume of the reactor for the chosen number of batches.
6. Full batches cover the demand.
7. The least filled batches don't exceed the largest surplus.

The code leaves out all numbers of batches that would make too much even in the smallest reactor.

The straight lines between the points are slightly below the true cost curve. The value of the model is therefore a lower bound, and the code computes the exact cost from the volumes. With 40 intervals, the difference is less than 0.01%.

Written directly, with the products of volumes and batches, the model is nonconvex, and SBB found no solution from its default start. The source also has a linear form, which writes the number of batches in binary digits.

## Run it

```bash
uv run python minlplib/reactor_choice/gamspy_model.py          # kport20
uv run python minlplib/reactor_choice/gamspy_model.py kport40
```

`kport20` fits the demo license, and `kport40` needs a full license. The numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

The solver is CPLEX, with a limit of 30 minutes.

| Instance | Variables | Constraints | Status | Cost per week | Reference value | Type |
|---|---|---|---|---|---|---|
| `kport20` | 894 | 966 | Optimal | 31.8093 | 31.8093 [1] | Published |
| `kport40` | 2,315 | 2,602 | Feasible, gap 0.35% | 37.1758 | 37.1758 [2] | Published |

For `kport40`, CPLEX stopped at the time limit. It found the published cost, but could only show that no solution costs less than 37.0475. The best lower bound on MINLPLib is 37.1756, so the published cost can't be improved by much. MINLPLib requires that all reactors are bought, while they are optional here. This makes no difference for the bound, because two reactors can't make all products in time.

The best volumes are 132.5 and 250 for `kport20`, and 20, 100 and 250 for `kport40`. The source gives the same volumes.

## Source

- **Problem:** Kallrath [3]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`kport`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_kport.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`kport20`](https://www.minlplib.org/kport20.html).
2. MINLPLib, instance [`kport40`](https://www.minlplib.org/kport40.html).
3. J. Kallrath, "Exact Computation of Global Minima of a Nonconvex Portfolio Optimization Problem", in *Frontiers in Global Optimization*, edited by C. A. Floudas and P. M. Pardalos, Kluwer Academic Publishers (2004), pages 237-254.
