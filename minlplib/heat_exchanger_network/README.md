# Heat exchanger network synthesis

A plant has hot streams that must be cooled and cold streams that must be heated. In a heat exchanger, a hot stream passes its heat on to a cold one. This saves steam and cooling water, but each exchanger costs money, and more if its area is large. Choose which streams meet and how much heat they exchange, so that the yearly cost is as low as possible.

This is the instance `synheat` of MINLPLib [1]. The problem is from a paper by Yee and Grossmann [2].

## Formulation

The network has two stages. In each stage, every hot stream can meet every cold one. The hot streams flow from stage 1 to stage 2, and the cold ones flow the other way. After the stages, water cools the hot streams and steam heats the cold ones as far as needed.

If a stream meets several others in a stage, it is split, and its parts are mixed again after the stage. The model assumes that all parts then have the same temperature. This keeps the constraints linear.

**Sets**

- $`i \in I`$: hot streams
- $`j \in J`$: cold streams
- $`k \in K = \{1, 2, 3\}`$: borders of the stages, from the hot end to the cold end. Stage $`k \in S = \{1, 2\}`$ is between the borders $`k`$ and $`k + 1`$.

**Parameters**

- $`T_i^0, T_i^1`$ and $`T_j^0, T_j^1`$: supply and target temperature of a stream (`hot_supply`, `hot_target`, `cold_supply` and `cold_target` in the code)
- $`C_i, C_j`$: heat that changes the temperature of the stream by one kelvin (`hot_capacity` and `cold_capacity`)
- $`Q_i = C_i (T_i^0 - T_i^1)`$ and $`Q_j = C_j (T_j^1 - T_j^0)`$: heat that a stream has to lose or gain (`surplus` and `need`)
- $`h_i, h_j, h^w, h^s`$: how well heat passes between a stream, the water or the steam and the wall of an exchanger (`hot_transfer`, `cold_transfer` and `transfer`)
- $`W^0 = 300, W^1 = 320`$: temperature of the water before and after a cooler
- $`V = 680`$: temperature of the steam
- $`\delta = 10`$: least difference of the temperatures in an exchanger (`least_difference`)
- $`c^u, c^a, c^w, c^s`$: cost of a unit, of its area, of the water and of the steam

**Variables**

- $`z_{ijk}, z_i, z_j \in \{0, 1\}`$: 1 if there is an exchanger in stage $`k`$, a cooler or a heater (`exchange`, `cooler` and `heater`)
- $`q_{ijk}, q_i, q_j \ge 0`$: heat that is exchanged, goes to the water or comes from the steam (`heat`, `cooling` and `heating`)
- $`t_{ik} \in [T_i^1, T_i^0]`$ and $`t_{jk} \in [T_j^0, T_j^1]`$: temperature of a stream at border $`k`$ (`hot_at` and `cold_at`)
- $`d_{ijk}, d_i, d_j \ge \delta`$: difference of the temperatures at border $`k`$, at the hot end of a cooler and at the cold end of a heater (`gap`, `cooler_gap` and `heater_gap`)

**Model**

The area of a unit depends on the mean of the temperature differences at its two ends. The right one is the logarithmic mean. The model uses an approximation by Chen, which is also defined if both differences are equal:

```math
\mu(a, b) = \left( a b \, \frac{a + b}{2} \right)^{1/3}
```

```math
\begin{aligned}
\min \quad & c^u \Big( \sum_{i \in I} \sum_{j \in J} \sum_{k \in S} z_{ijk} + \sum_{i \in I} z_i + \sum_{j \in J} z_j \Big) + c^w \sum_{i \in I} q_i + c^s \sum_{j \in J} q_j \\
& + c^a \sum_{i \in I} \sum_{j \in J} \sum_{k \in S} \frac{q_{ijk} \left( 1 / h_i + 1 / h_j \right)}{\mu(d_{ijk}, d_{ij,k+1})} \\
& + c^a \sum_{i \in I} \frac{q_i \left( 1 / h_i + 1 / h^w \right)}{\mu(T_i^1 - W^0, d_i)} + c^a \sum_{j \in J} \frac{q_j \left( 1 / h_j + 1 / h^s \right)}{\mu(V - T_j^1, d_j)} \\
\text{s.t.} \quad & C_i \left( t_{ik} - t_{i,k+1} \right) = \sum_{j \in J} q_{ijk} && \forall i \in I, k \in S \\
& C_j \left( t_{jk} - t_{j,k+1} \right) = \sum_{i \in I} q_{ijk} && \forall j \in J, k \in S \\
& t_{i1} = T_i^0, \quad C_i \left( t_{i3} - T_i^1 \right) = q_i && \forall i \in I \\
& t_{j3} = T_j^0, \quad C_j \left( T_j^1 - t_{j1} \right) = q_j && \forall j \in J \\
& q_{ijk} \le \min(Q_i, Q_j) \, z_{ijk} && \forall i \in I, j \in J, k \in S \\
& q_i \le Q_i z_i, \quad q_j \le Q_j z_j && \forall i \in I, j \in J \\
& d_{ijk} \le t_{ik} - t_{jk} + \Gamma_{ij} \left( 1 - z_{ijk} \right) && \forall i \in I, j \in J, k \in S \\
& d_{ij,k+1} \le t_{i,k+1} - t_{j,k+1} + \Gamma_{ij} \left( 1 - z_{ijk} \right) && \forall i \in I, j \in J, k \in S \\
& d_i \le t_{i3} - W^1, \quad d_j \le V - t_{j1} && \forall i \in I, j \in J
\end{aligned}
```

The objective adds up the units, the water, the steam and the areas. The constraints say, in order:

1. Hot streams lose heat in a stage.
2. Cold streams gain it.
3. The water removes the rest of the heat from a hot stream.
4. The steam adds the rest to a cold stream.
5. Streams only exchange heat if there is an exchanger.
6. The same holds for coolers and heaters.
7. These two constraints limit the differences at both ends of an exchanger. Without an exchanger, $`\Gamma_{ij} = \max(0, T_j^1 - T_i^1 + \delta)`$ switches them off (`slack`).
8. The last line does the same for coolers and heaters.

**Differences from the source**

- The source calculates the cube root with an exponent of 0.33333 instead of $`1/3`$. This makes its cost higher by about 2. With its exponent, our model gives its value, 154,997.33.
- The source leaves $`\delta`$ out of $`\Gamma_{ij}`$. In general, this can limit the temperatures even if there is no exchanger. With this data, it makes no difference.

## Run it

```bash
uv run python minlplib/heat_exchanger_network/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

SBB, GAMSPy's default solver for this model, found a solution but can't prove that it is optimal.

| Instance | Variables | Constraints | Cost per year | Reference value | Type |
|---|---|---|---|---|---|
| `synheat` | 52 | 44 | 154,995.48 | 154,997.33 [1] | Published |

The page of the instance lists a lower bound by BARON that is equal to the reference value, so the solution is a global optimum for the exponent of the source. The slightly different exponent changes the cost only by about 2.

The best network has three exchangers, two coolers and one heater:

| Stage | From | To | Heat |
|---|---|---|---|
| 1 | Hot stream 1 | Cold stream 1 | 682.3 |
| 2 | Hot stream 1 | Cold stream 2 | 1,950.0 |
| 2 | Hot stream 2 | Cold stream 1 | 2,426.6 |
| End | Hot stream 1 | Water | 167.7 |
| End | Hot stream 2 | Water | 1,973.4 |
| End | Steam | Cold stream 1 | 491.1 |

No stream has to be split. The source gives no units for the temperatures, the heat and the cost. We assume kelvins.

MINLPLib has other instances of heat exchanger networks, such as `ex1243` and `ex1244`. We only include `synheat`.

## Source

- **Problem:** Yee and Grossmann [2]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`synheat`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_synheat.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`synheat`](https://www.minlplib.org/synheat.html).
2. T. F. Yee and I. E. Grossmann, "Simultaneous Optimization Models for Heat Integration - II. Heat Exchanger Network Synthesis", *Computers and Chemical Engineering* 14, 10 (1990), pages 1165-1184.
