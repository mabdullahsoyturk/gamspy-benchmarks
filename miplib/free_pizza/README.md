# Free pizza vouchers

You order some pizzas and have some vouchers. With a voucher, you pay for a number of pizzas and get some others for free. The free pizzas can't be more expensive than the paid ones of the same voucher. Each voucher can be used once. Decide which pizzas are free, so that you pay as little as possible.

This problem is from the MiniZinc Challenge, and MIPLIB has two instances [1, 2]. MIPLIB lists both as open, so it knows no proof that the best known values are optimal. CPLEX proves them with this model.

## Formulation

The original model decides for each pizza which voucher it belongs to. This model only decides how many vouchers of each type are ready at each point of the price list. That is enough: when a voucher is ready, all of its paid pizzas come before the free ones, so the free pizzas are not more expensive.

**Sets**

- $`P`$: pizzas, sorted by price. The most expensive one is first.
- $`V`$: types of vouchers. Vouchers of the same type have the same numbers.

**Parameters**

- $`c_p`$: price of the pizza (`price`)
- $`n_v`$: number of vouchers of this type (`number`)
- $`b_v`$: pizzas to pay for with a voucher (`to_buy`)
- $`g_v`$: pizzas that are free with it (`to_get`)

**Variables**

- $`x_p \in \{0, 1\}`$: 1 if the pizza is free (`is_free`)
- $`r_{vp} \in \{0, \dots, n_v\}`$: number of vouchers whose paid pizzas are all among the first $`p`$ pizzas (`ready`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{p} c_p (1 - x_p) \\
\text{s.t.} \quad & r_{vp} \ge r_{v,p-1} && \forall v,\ p > 1 \\
& \sum_{v} b_v r_{vp} \le p - \sum_{q \le p} x_q && \forall p \\
& \sum_{q \le p} x_q \le \sum_{v} g_v r_{vp} && \forall p
\end{aligned}
```

The constraints say, in order:

1. A voucher that is ready stays ready.
2. There are enough paid pizzas for the vouchers that are ready.
3. There are not more free pizzas than the vouchers that are ready allow.

## Run it

```bash
uv run python miplib/free_pizza/gamspy_model.py           # pizza6
uv run python miplib/free_pizza/gamspy_model.py pizza27
```

All instances fit the demo license. The code downloads them when they are first used, except for `pizza6`.

## Results

CPLEX proved all these results.

| Instance | Pizzas | Vouchers | Variables | Constraints | Price | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `pizza6` | 10 | 9 | 100 | 101 | 210 | 210 | Proven |
| `pizza27` (`pizza27i`) | 180 | 4 | 540 | 718 | 701,882 | 701,882 [1] | Published |
| `pizza39` | 190 | 8 | 570 | 758 | 755,226 | 755,226 | Proven |
| `pizza45` | 140 | 4 | 700 | 836 | 511,337 | 511,337 | Proven |
| `pizza78` (`pizza78i`) | 200 | 7 | 400 | 599 | 564,039 | 564,039 [1] | Published |

The tests also compute the optimum of `pizza6`, `pizza27` and `pizza78` without the model. They go through the pizzas in the order of the prices and keep all states of the vouchers. The values are the same.

The two instances have 311,316 and 385,067 variables in MIPLIB, because they come from a model for other solvers that was translated automatically.

## Source

- **Problem and data:** the problem `freepizza` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/freepizza) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all instances.

References:

1. MIPLIB 2017, instances [`pizza27i`](https://miplib.zib.de/instance_details_pizza27i.html) and [`pizza78i`](https://miplib.zib.de/instance_details_pizza78i.html).
2. MiniZinc benchmarks, problem `freepizza`.
