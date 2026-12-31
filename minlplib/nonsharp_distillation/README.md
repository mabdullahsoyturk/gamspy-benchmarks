# Nonsharp distillation sequences

A plant has a mixture of three components, A, B and C, and needs two products with other amounts of them. Two distillation columns can separate the mixture. Column 1 separates A from B, and column 2 separates B from C. The separation is nonsharp: a part of each key component may end up at the wrong end. Parts of the mixture can also go around the columns. Choose the columns and all flows so that the cost is as low as possible.

These are the instances `nous1` and `nous2` of MINLPLib [1, 2]. The problem is from a paper by Aggarwal and Floudas [3].

## Formulation

**Sets**

- $`c \in C`$: components, from the lightest to the heaviest
- $`i, h \in I`$: columns
- $`s \in S`$: ends of a column, top and bottom
- $`p \in P`$: products
- $`K`$: for each column and end, the key component that should go there (`key` in the code). In column 1, A goes to the top and B to the bottom. In column 2, B goes to the top and C to the bottom.
- $`Z`$: for each column and end, the component that never gets there (`absent`). These are C at the top of column 1 and A at the bottom of column 2.
- $`L`$: ends that can feed the other column (`link`). These are the bottom of column 1 and the top of column 2.

**Parameters**

- $`F`$: amount of the feed
- $`z_c`$: part of the component in the feed (`share`)
- $`d_{cp}`$: amount of the component in the product (`wanted`)
- $`\alpha_i`$: fixed cost of a column (`fixed_cost`)
- $`\beta_{ic}`$: cost for each amount of a component that enters the column (`flow_cost`)
- $`\gamma_{is}`$: cost for each amount that enters, times the recovery at an end (`recovery_cost`)

**Variables**

- $`y_i \in \{0, 1\}`$: 1 if the column is built (`use`)
- $`f_i, b_p \ge 0`$: feed that goes to a column, or around the columns to a product (`feed` and `bypass`)
- $`e_{ic} \in [0, F z_c]`$: amount of a component that enters the column (`enter`). The limit is from the source. It matters if a part of the flow goes back and forth between the columns.
- $`g_{is} \ge 0`$: flow at an end of the column (`leave`)
- $`t_{is} \ge 0`$: flow from there to the other column, which is 0 outside of $`L`$ (`pass_on`)
- $`q_{isp} \ge 0`$: flow from there to a product (`deliver`)
- $`x_{isc} \in [0, 1]`$: part of the component in the flow, which is 0 in $`Z`$ (`content`)
- $`r_{is} \in [0.85, 1]`$: recovery, the part of the key component that reaches the end where it should go (`recovery`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} \left( \alpha_i y_i + \sum_{c \in C} \beta_{ic} e_{ic} + \sum_{s \in S} \gamma_{is} r_{is} \sum_{c \in C} e_{ic} \right) \\
\text{s.t.} \quad & \sum_{i \in I} f_i + \sum_{p \in P} b_p = F \\
& g_{is} = t_{is} + \sum_{p \in P} q_{isp} && \forall i \in I, s \in S \\
& e_{ic} = z_c f_i + \sum_{(h, s) \in L, h \ne i} x_{hsc} t_{hs} && \forall i \in I, c \in C \\
& e_{ic} = \sum_{s \in S} x_{isc} g_{is} && \forall i \in I, c \in C \\
& r_{is} e_{ic} = x_{isc} g_{is} && \forall (i, s, c) \in K \\
& \sum_{c \in C} x_{isc} = 1 && \forall i \in I, s \in S \\
& z_c b_p + \sum_{i \in I} \sum_{s \in S} x_{isc} q_{isp} = d_{cp} && \forall c \in C, p \in P \\
& \sum_{c \in C} e_{ic} \le F y_i && \forall i \in I
\end{aligned}
```

The constraints say, in order:

1. The feed goes to the columns and around them.
2. What leaves an end of a column goes to the other column or to a product.
3. A column gets a part of the feed and a part of the other column's output.
4. What enters a column also leaves it.
5. This defines the recoveries.
6. The parts in a flow add up to 1.
7. The products have the right amounts of all components.
8. Only a column that is built has a feed.

The model multiplies flows and their contents, so it is nonconvex, and SBB only looks for local optima. The code starts it from five random points.

**Difference from the source**

In the source, the cost depends on the part of each component in the column's feed. That part times the feed is just the amount $`e_{ic}`$, so the variables for these parts aren't needed.

## Run it

```bash
uv run python minlplib/nonsharp_distillation/gamspy_model.py        # nous2
uv run python minlplib/nonsharp_distillation/gamspy_model.py nous1
```

Both instances fit the demo license. They are so small that their numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

SBB, GAMSPy's default solver for this model, found these solutions but can't prove that they are optimal.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `nous1` | 44 | 33 | 1.567072 | 1.567072 [1] | Published |
| `nous2` | 44 | 33 | 0.625967 | 0.625967 [2] | Published |

MINLPLib lists lower bounds that are equal to these values, so the solutions are global optima. In a test with 30 random starts, all of them found the best solution of `nous2`, and 18 that of `nous1`. The other 12 ended at a cost of 1.652.

- **`nous2`:** column 1 is enough. It gets 71 % of the feed. Its top becomes a part of product 1, and its bottom a part of product 2. The rest of the feed goes around it.
- **`nous1`:** both columns are built. Column 2 gets 29 % of the feed, and its top goes on to column 1. The rest of the feed goes around both.

## Source

- **Problem:** Aggarwal and Floudas [3]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`nsharpx`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_nsharpx.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Its numbers are those of `nous2`. The instance `nous1` has other products, whose amounts are the right-hand sides of six equations in [its file on MINLPLib](https://www.minlplib.org/gms/nous1.gms). Its original source, the MINOPT Model Library, is only left in the [Internet Archive](https://web.archive.org/web/2012id_/http://titan.princeton.edu:80/MINOPT/modlib/Tests/nous1.dat), which we couldn't open. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`nous1`](https://www.minlplib.org/nous1.html).
2. MINLPLib, instance [`nous2`](https://www.minlplib.org/nous2.html).
3. A. Aggarwal and C. A. Floudas, "Synthesis of General Distillation Sequences - Nonsharp Separations", *Computers and Chemical Engineering* 14, 6 (1990), pages 631-653.
