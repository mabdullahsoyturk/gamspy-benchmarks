# Tank size design

A plant makes three products, one after the other, and repeats the same cycle again and again. While one product is made, the others are sold from their tanks. Long campaigns need few setups but large tanks. Choose the order and length of the campaigns and the sizes of the tanks, so that a ton costs as little as possible.

This is the instance `tanksize` of MINLPLib [1]. The problem is from a paper by Rebennack, Kallrath and Pardalos [2].

## Formulation

**Sets**

- $`p \in P`$: products
- $`n \in N`$: campaigns of a cycle, where the last one is followed by the first one

**Parameters**

- $`D_p`$: demand per day (`demand` in the code)
- $`\underline{r}_p, \overline{r}_p`$: least and most amount made in a day (`min_rate` and `max_rate`)
- $`\underline{d}_p, \overline{d}_p`$: shortest and longest production in days (`min_run` and `max_run`)
- $`t_p`$: days to prepare a campaign (`setup_time`)
- $`\underline{S}_p, \overline{S}_p`$: least stock and largest tank (`min_stock` and `max_stock`)
- $`c^{\text{setup}}_p`$: cost to prepare a campaign (`setup_cost`)
- $`c^{\text{stock}}_p`$: storage cost per ton and day (`storage_cost`)
- $`b`$: cost per day of a tank, for the square root of its size (`tank_cost`)

**Variables**

- $`y_{pn} \in \{0, 1\}`$: 1 if campaign $`n`$ makes product $`p`$ (`make`)
- $`x_{pn} \ge 0`$: days that campaign $`n`$ makes product $`p`$ (`run`)
- $`q_{pn} \ge 0`$: amount of product $`p`$ made in campaign $`n`$ (`amount`)
- $`s_{pn} \ge \underline{S}_p`$: stock when campaign $`n`$ starts (`stock`)
- $`z_p`$: size of the tank (`tank`)
- $`d_n`$: days of campaign $`n`$, including its setup (`duration`)
- $`T`$: days of a cycle (`cycle`)

**Model**

```math
\begin{aligned}
\min \quad & \frac{1}{\sum_{p \in P} D_p} \left( b \sum_{p \in P} \sqrt{z_p} + \frac{1}{T} \sum_{p \in P} \sum_{n \in N} \left( c^{\text{setup}}_p y_{pn} + c^{\text{stock}}_p d_n \left( \frac{s_{pn} + s_{p,n+1}}{2} - \underline{S}_p \right) \right) \right) \\
\text{s.t.} \quad & \sum_{p \in P} y_{pn} = 1 && \forall n \in N \\
& \underline{d}_p y_{pn} \le x_{pn} \le \overline{d}_p y_{pn} && \forall p \in P, n \in N \\
& \underline{r}_p x_{pn} \le q_{pn} \le \overline{r}_p x_{pn} && \forall p \in P, n \in N \\
& d_n = \sum_{p \in P} \left( t_p y_{pn} + x_{pn} \right) && \forall n \in N \\
& T = \sum_{n \in N} d_n \\
& s_{p,n+1} = s_{pn} + q_{pn} - D_p d_n && \forall p \in P, n \in N \\
& s_{pn} \le z_p \le \overline{S}_p && \forall p \in P, n \in N
\end{aligned}
```

The objective is the cost per day divided by the demand per day. It consists of the tanks, the setups and the storage. As in the source, storage only costs something above the least stock, and the average stock of a campaign is the mean of the stocks at its start and end.

The constraints say, in order:

1. Each campaign makes one product. There are three campaigns, and each product needs one, so none can be left out.
2. A campaign isn't too short or too long, and the other products aren't made during it.
3. The plant can run faster or slower, but only within limits.
4. A campaign consists of a setup and a run.
5. The campaigns fill the cycle.
6. The stock grows by what is made and shrinks by what is sold.
7. The stock fits into the tank.

A cycle has no natural start. The code therefore lets it start with product P1, at its lowest stock.

The source multiplies the length of a campaign by its binary variables. Here, the days $`x_{pn}`$ are separate for each product, which makes all constraints linear. Only the objective is nonconvex, and the solver looks for a local optimum.

## Run it

```bash
uv run python minlplib/tank_size_design/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

SBB, GAMSPy's default solver for this model, found a solution but can't prove that it is optimal.

| Instance | Variables | Constraints | Cost per ton | Reference value | Type |
|---|---|---|---|---|---|
| `tanksize` | 43 | 61 | 1.26864 | 1.26864 [1] | Published |

MINLPLib lists a lower bound that is equal to this value, so the solution is a global optimum.

A cycle takes 11.3 days and makes P1, P3 and P2 in this order. The other order costs the same. The tanks hold 683, 622 and 253 tons, which is only a little more than the least stocks of 643, 536 and 214.

## Source

- **Problem:** Rebennack, Kallrath and Pardalos [2]. We used the description and the equations in the GAMS Model Library as the problem definition.
- **Data:** the model [`tanksize`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_tanksize.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`tanksize`](https://www.minlplib.org/tanksize.html).
2. S. Rebennack, J. Kallrath and P. M. Pardalos, "Optimal Storage Design for a Multi-Product Plant: A Non-Convex MINLP Formulation", *Computers and Chemical Engineering* 35 (2011), pages 255-271.
