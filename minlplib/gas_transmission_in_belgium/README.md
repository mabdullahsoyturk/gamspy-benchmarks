# Gas transmission in Belgium

Towns in Belgium get gas through a network of 24 pipes. Six places can sell gas, some of it cheaper than the rest. Gas only flows to a place with a lower pressure, unless a compressor helps. Decide how much gas is bought and how it flows, so that all towns are supplied at the lowest cost.

This is the problem of the instances `gastrans` and `gastransnlp` of MINLPLib [1, 2]. It is from a paper by de Wolf and Smeers [3].

## Formulation

**Sets**

- $`i \in I`$: towns
- $`a \in A`$: pipes, where $`C \subset A`$ have a compressor (`compressor` in the code)
- $`s(a), e(a)`$: towns at the start and the end of the pipe (`starts` and `ends`)

**Parameters**

- $`c_i`$: price of gas (`price`)
- $`\underline{q}_i, \overline{q}_i`$: limits for the supply minus the demand (`least_supply` and `most_supply`). For a town that uses gas, the upper limit is negative and there is no lower limit.
- $`\underline{p}_i, \overline{p}_i`$: smallest and largest pressure
- $`k_a`$: how well gas flows through the pipe (`capacity`). It grows with the diameter and shrinks with the length.

**Variables**

- $`\underline{q}_i \le q_i \le \overline{q}_i`$: supply minus demand (`supply`)
- $`\underline{p}_i^2 \le \pi_i \le \overline{p}_i^2`$: squared pressure (`square`)
- $`f_a`$: flow from the start to the end of the pipe (`flow`). It is negative if the gas flows the other way, which isn't possible with a compressor.

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} c_i q_i \\
\text{s.t.} \quad & q_i + \sum_{a : e(a) = i} f_a = \sum_{a : s(a) = i} f_a && \forall i \in I \\
& f_a |f_a| = k_a \left( \pi_{s(a)} - \pi_{e(a)} \right) && \forall a \in A \setminus C \\
& -f_a^2 \ge k_a \left( \pi_{s(a)} - \pi_{e(a)} \right) && \forall a \in C
\end{aligned}
```

The objective is the cost of the gas. The constraints say, in order:

1. No gas gets lost in a town.
2. In a pipe, the squared flow is proportional to the difference of the squared pressures. This is Weymouth's equation. The absolute value gives the flow the right sign.
3. In a pipe with a compressor, the pressure at the end can be higher. The more gas flows, the more the pressure has to rise. This is how the source describes a compressor. Its cost doesn't count.

The second constraint makes the model nonconvex. In GAMSPy, $`f |f|`$ is `sign_power(flow, 2)`. It has no slope at 0, so the solver starts with a flow of 1.

MINLPLib has two versions. `gastransnlp` is this model, and `gastrans` has a binary variable for the direction of each flow. Both have the same best value.

## Run it

```bash
uv run python minlplib/gas_transmission_in_belgium/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `gastransnlp`, `gastrans` | 64 | 44 | 89.0858 | 89.0858 [1, 2] | Published |

It is also a global optimum, and this is easy to see. Without any pipes and pressures, the best plan is to buy as much of the cheapest gas as possible. This can't cost more than the real plan. The test computes the cost of this simple plan, and it is the same. So the network of Belgium can use all of the cheap gas:

| Seller | Price | Bought (million cubic meters a day) | Most available |
|---|---|---|---|
| Anderlues | 0 | 1.200 | 1.200 |
| Peronnes | 1.68 | 0.960 | 0.960 |
| Voeren | 1.68 | 22.012 | 22.012 |
| Dudzele, Loenhout, Zeebrugge | 2.28 | 22.146 | 24.794 |

The last three have the same price, so the best plan isn't unique.

The prices are in dollars per million BTU, a unit of energy, while the amounts are volumes. As in the source, they are multiplied without a conversion, so the cost isn't an amount in dollars.

## Source

- **Problem:** de Wolf and Smeers [3]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`gastrans`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_gastrans.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`gastransnlp`](https://www.minlplib.org/gastransnlp.html).
2. MINLPLib, instance [`gastrans`](https://www.minlplib.org/gastrans.html).
3. D. de Wolf and Y. Smeers, "The Gas Transmission Problem Solved by an Extension of the Simplex Algorithm", *Management Science* 46, 11 (2000), pages 1454-1465.
