# Multiperiod blending

Some supplies with different qualities arrive in each period. They are mixed in tanks, and the mixtures are sold. Each product has limits for its quality. Decide the flows in each period so that the profit is largest.

These are the instances `mpbp` of MINLPLib [1]. Lotero and others studied this problem [2], and the instances are by Ovalle and others [3].

## Formulation

**Sets**

- $`S`$: supplies
- $`B`$: tanks
- $`D`$: products
- $`E`$: pipes, from supplies to tanks, between tanks, and from tanks to products (`pipe` in the code)
- $`T`$: periods
- $`A`$: properties, such as the sulfur content

**Parameters**

- $`l_{nk}, u_{nk}`$: least and largest flow if a pipe is used (`least`, `most`)
- $`\alpha_{nk}`$: cost of a pipe for a period with flow (`fixed_cost`)
- $`\beta_{nk}`$: cost of a unit of flow (`unit_cost`)
- $`g_{st}`$: supply that arrives (`supply`)
- $`p_s`$: price of a supply (`price`)
- $`r_d`$: revenue of a product (`revenue`)
- $`h_b`$: capacity of a tank (`capacity`)
- $`q_{sa}`$: quality of a supply (`quality`)
- $`\underline{q}_{ad}, \overline{q}_{ad}`$: least and most quality of a product (`least_quality`, `most_quality`)
- $`\underline{m}_{dt}, \overline{m}_{dt}`$: least and most sales (`least_sales`, `most_sales`)

**Variables**

- $`f_{nkt} \ge 0`$: flow through a pipe (`flow`)
- $`x_{nkt} \in \{0, 1\}`$: 1 if a pipe is used (`use`)
- $`y_{bt} \in \{0, 1\}`$: 1 if a tank can be filled, 0 if it can be emptied (`fill`)
- $`c_{sbt} \ge 0`$: amount of a supply in a tank after the period (`content`). It is 0 before the first period.
- $`w_{sbkt} \ge 0`$: amount of a supply in the flow from tank $`b`$ to $`k`$ (`part_flow`)
- $`z_{bkt} \in [0, 1]`$: part of the content of tank $`b`$ that goes to $`k`$ (`share`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{t \in T} \Big( \sum_{(b,d) \in E} r_d f_{bdt} - \sum_{(s,b) \in E} p_s f_{sbt} - \sum_{(n,k) \in E} (\alpha_{nk} x_{nkt} + \beta_{nk} f_{nkt}) \Big) \\
\text{s.t.} \quad & l_{nk} x_{nkt} \le f_{nkt} \le u_{nk} x_{nkt} && \forall (n,k) \in E,\ t \\
& x_{nbt} \le y_{bt} && \forall (n,b) \in E,\ t \\
& x_{bkt} \le 1 - y_{bt} && \forall (b,k) \in E,\ t \\
& \sum_{(s,b) \in E} f_{sbt} = g_{st} && \forall s, t \\
& \underline{m}_{dt} \le \sum_{(b,d) \in E} f_{bdt} \le \overline{m}_{dt} && \forall d, t \\
& f_{bkt} = \sum_{s \in S} w_{sbkt} && \forall (b,k) \in E,\ t \\
& \sum_{s \in S} c_{sbt} \le h_b && \forall b, t \\
& c_{sbt} = c_{sb,t-1} + f_{sbt} + \sum_{(e,b) \in E,\ e \in B} w_{sebt} - \sum_{(b,k) \in E} w_{sbkt} && \forall s, b, t \\
& \sum_{s \in S} (q_{sa} - \underline{q}_{ad}) w_{sbdt} \ge 0 && \forall a,\ (b,d) \in E,\ t \\
& \sum_{s \in S} (q_{sa} - \overline{q}_{ad}) w_{sbdt} \le 0 && \forall a,\ (b,d) \in E,\ t \\
& w_{sbkt} = z_{bkt} c_{sb,t-1} && \forall s,\ (b,k) \in E,\ t
\end{aligned}
```

The constraints say, in order:

1. A used pipe has a least and a largest flow.
2. A tank can only be filled in a period with $`y_{bt} = 1`$,
3. and it can only be emptied in the other ones.
4. All supplies go to a tank at once.
5. The sales are within their limits.
6. A flow is the sum of its supplies.
7. The content fits in the tank.
8. The content of a tank changes with the flows. The term $`f_{sbt}`$ is only there if a pipe goes from $`s`$ to $`b`$.
9. The quality of each flow to a product is within the limits (two constraints).
10. The supplies in a tank are mixed, so all of them leave it with the same share.

Only the last constraint is nonlinear. The code finds a plan in two steps:

1. A tank can only send out one, two, … or eight eighths of its content to a pipe. Then the last constraint is linear: a binary variable chooses the share (`choose`), and `leaves` is the content if this share is chosen, else 0. CPLEX solves this model.
2. The pipes that are used in each period stay fixed, and the shares are free again. SBB solves the full model with the first plan as the start.

## Run it

```bash
uv run python minlplib/multiperiod_blending/gamspy_model.py          # mpbp_06
uv run python minlplib/multiperiod_blending/gamspy_model.py mpbp_46
```

Both models of `mpbp_06` fit the demo license. `mpbp_46` needs a full one. The code downloads all instances except `mpbp_06` when they are first used.

## Results

| Instance | Variables | Constraints | Profit | Reference value | Type |
|---|---|---|---|---|---|
| `mpbp_06` | 452 | 726 | 337.155 | 296.9225 [1] to 405.938 | Bounded |
| `mpbp_46` | 1,972 | 2,742 | 5,986.067 | 5,364.196 [1] to 6,078.54 | Bounded |

Both plans are better than the best ones on MINLPLib. They are also feasible in MINLPLib's own files, with the same profits.

We don't know if the plans are optimal. Without the last constraint, the model is linear, and CPLEX proved that its largest profit is 405.938 for `mpbp_06` and 6,078.54 for `mpbp_46`. No plan can have a larger profit than this. So the profit of `mpbp_46` is at most 1.6% below the best one.

The linear model of the first step has 1,842 variables and 1,986 constraints for `mpbp_06`, and its best plan has a profit of 290.558. For `mpbp_46`, it has 10,200 variables and 10,926 constraints. CPLEX stops there after ten minutes without proving the optimum, so the plan can be a different one on another computer.

MINLPLib has 20 of the 60 instances of the source. It also has the instances `blend029` to `blend852` of this problem. Their data is on minlp.org. We don't include them.

## Source

- **Problem and data:** the [files](https://github.com/arshb11/mpbp-instances) of Ovalle and others [3], which have an [MIT license](DATA_LICENSE), © 2025 Arsh Bhatia.

References:

1. MINLPLib, instances [`mpbp_06`](https://www.minlplib.org/mpbp_06.html), [`mpbp_46`](https://www.minlplib.org/mpbp_46.html) and others.
2. I. Lotero, F. Trespalacios, I. E. Grossmann, D. J. Papageorgiou and M.-S. Cheon, "An MILP-MINLP decomposition method for the global optimization of a source based model of the multiperiod blending problem", *Computers & Chemical Engineering* 87 (2016), 13–35.
3. D. Ovalle, A. Bhatia, C. D. Laird and I. E. Grossmann, "A logic-based decomposition for the global optimization of the multiperiod blending problem using symmetry-breaking cuts", *Industrial & Engineering Chemistry Research* 65 (2026), 3981–3998.
