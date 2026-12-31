# Carton board cutting stock

A factory makes board for carton boxes. The board comes out of the machine as a long band, and knives cut it into strips. A pattern says how many strips of which orders are next to each other, and how long the machine runs like this. The rest at the side is waste. Fill all orders with as little waste as possible.

These are the instances `carton7` and `carton9` of MINLPLib [1], with 7 and 9 orders.

## Formulation

The board has three layers of paper: a flat one outside, a wave in the middle and a flat one inside. Each order needs certain kinds of paper, and each pattern has its own kinds.

**Sets**

- $`i, j \in I`$: orders
- $`p \in P`$: patterns, of which not all must be used
- $`n \in \{1, \dots, 4\}`$: strips of an order next to each other
- $`w \in W`$: widths of the paper in mm
- $`F`$: orders and patterns that fit (`fits` in the code)
- $`A`$: pairs of orders that can't be in the same pattern (`apart`)

**Parameters**

- $`b_i, \ell_i, w_i`$: number of boxes, and length and width of the board for one box in mm (`boxes`, `length` and `width`)
- $`c_p`$: cost of one m² of waste (`waste_cost`)

**Variables**

- $`u_p \in \{0, 1\}`$: 1 if the pattern is used (`use`)
- $`x_{ipn} \in \{0, 1\}`$: 1 if the pattern has $`n`$ strips of the order (`cut`)
- $`y_{wp} \in \{0, 1\}`$: 1 if the paper has this width (`paper`)
- $`r_p \ge 0`$: length of the pattern in m (`run`)
- $`r_{ipn}, r_{wp} \ge 0`$: the same length if $`x_{ipn}`$ or $`y_{wp}`$ is 1, and 0 otherwise (`run_cut` and `run_paper`)

**Model**

```math
\begin{aligned}
\min \quad & 10 \sum_{p \in P} u_p + \sum_{p \in P} \frac{c_p}{1000} \left( \sum_{w \in W} w\, r_{wp} - \sum_{i, n} n\, w_i\, r_{ipn} \right) \\
\text{s.t.} \quad & \sum_{i, n} n\, x_{ipn} \le 4 u_p && \forall p \in P \\
& \sum_{i, n} x_{ipn} \le 2 u_p && \forall p \in P \\
& \sum_n x_{ipn} \le 1 && \forall (i, p) \in F \\
& \sum_n (x_{ipn} + x_{jpn}) \le 1 && \forall (i, j) \in A,\ p \in P \\
& \sum_{w \in W} y_{wp} = u_p && \forall p \in P \\
& 20 u_p \le \sum_{w \in W} w\, y_{wp} - \sum_{i, n} n\, w_i\, x_{ipn} \le 200 u_p && \forall p \in P \\
& 500 u_p \le r_p \le 2000 u_p && \forall p \in P \\
& r_p - 2000 (1 - x_{ipn}) \le r_{ipn} \le r_p, \quad r_{ipn} \le 2000 x_{ipn} && \forall (i, p) \in F,\ n \\
& \sum_{w \in W} r_{wp} = r_p, \quad r_{wp} \le 2000 y_{wp} && \forall p \in P,\ w \in W \\
& b_i \le \frac{1000}{\ell_i} \sum_{p, n} n\, r_{ipn} \le 1.5 b_i && \forall i \in I
\end{aligned}
```

All sums only have orders and patterns that fit. The constraints say, in order:

1. A pattern has at most four strips.
2. They are from at most two orders.
3. There is only one number of strips.
4. Some orders can't be in the same pattern.
5. The paper has one width.
6. The waste at the side is between 20 and 200 mm wide.
7. A pattern is between 500 and 2,000 m long.
8. This makes $`r_{ipn}`$ the length of the pattern, or 0.
9. The same holds for $`r_{wp}`$.
10. Each order gets enough boxes, but at most 50% more.

The source multiplies the length of a pattern with the numbers of strips, which is not convex. We have a binary variable for each number of strips instead. So our model is linear, and it has the same solutions.

We also leave out two things that don't change the result:

- **Width of each layer:** in the source, the three layers can have different widths. But all layers have the same limits, so the narrowest possible paper is the best for each of them.
- **Paper in stock:** there is always enough. The scarcest paper in these instances has 32,737 m, and all patterns together can't use more than 23,000 m of it.

## Run it

```bash
uv run python minlplib/carton_cutting_stock/gamspy_model.py            # carton7
uv run python minlplib/carton_cutting_stock/gamspy_model.py carton9
```

Both instances fit the demo license. The numbers are in the folder [data](data) and in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

CPLEX proved that both solutions are optimal.

| Instance | Orders | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|
| `carton7` | 7 | 264 | 438 | 191.7295 | 191.7295 [1] | Published |
| `carton9` | 9 | 312 | 599 | 205.1371 | 205.1371 [1] | Published |

The source has lists of what fits together, and we use them. But two entries look like mistakes, because they don't agree with the kinds of paper:

- **`carton7`:** orders 1, 2 and 6 can't be in pattern 1, which has the paper they need. But they can be in pattern 4, which has other paper. Order 7 can only be in patterns 6 to 8, which also have other paper. If each order can be in exactly the patterns with its paper, the cost is 179.3897.
- **`carton9`:** orders 5 and 9 need the same paper but can't be in the same pattern. If they can, the cost is 191.8771.

A test checks both numbers.

## Source

- **Problem and data:** Rodriguez and Vecchietti [2]. The numbers are from their files `MINLP-7-orders.txt` and `MINLP-9-orders.txt`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.

References:

1. MINLPLib, instances [`carton7`](https://www.minlplib.org/carton7.html) and [`carton9`](https://www.minlplib.org/carton9.html).
2. M. A. Rodriguez and A. Vecchietti, "Cutting Stock Optimization Problem for the Production of Carton Board Boxes", [minlp.org, problem 96](https://www.minlp.org/library/problem/index.php?i=96) (2010).
