# Hydrodealkylation of toluene

A chemical plant makes benzene from toluene and hydrogen. The reaction also makes methane and a little diphenyl. The gas is cooled, so that benzene and toluene become liquid. Columns separate the liquid, and toluene and hydrogen go back to the reactor. There are different ways to build the plant, such as two kinds of reactors. Choose the units and how each one is run, so that the yearly profit is as high as possible.

This is the instance `hda` of MINLPLib [1]. The problem is from a paper by Kocis and Grossmann [2].

## The plant

The plant has 50 possible units and 72 streams between them. They are listed in [units.csv](data/units.csv), with the stream numbers of the source. The heat exchanger has two rows there, one for each side. A **switch** sends a stream to one of two branches, and a **junction** is the place where the branches meet again:

| Switch | Choice |
|---|---|
| `hydrogen-switch` | use the hydrogen feed as it is (stream 2), or clean it with a membrane (3) |
| `reactor-switch` | a reactor that gets hot (10), or one that is cooled (12) |
| `stabilizer-switch` | remove gas from the liquid with a flash at low pressure (23), or with a column (24) |
| `toluene-switch` | remove diphenyl from toluene with a column (33), or with a flash (37) |
| `purge-switch` | burn a part of the gas (53), or first recover hydrogen from it with a membrane (54) |
| `recycle-switch` | send the rest back to the reactor (59), or first wash benzene out of it in an absorber (61) |

There is one more choice: if the absorber isn't used, nothing may go there.

## Formulation

The model is long, so this section only has the main parts. The code has the same order.

**Sets**

- $`u \in U`$: units, each with inlets $`I_u`$ and outlets $`O_u`$ (`inlet` and `outlet` in the code)
- $`s \in S`$: streams
- $`c \in C`$: hydrogen, methane, benzene, toluene and diphenyl

**Variables**

- $`f_{sc} \ge 0`$ and $`F_s = \sum_{c \in C} f_{sc}`$: amount in kmol per minute (`flow` and `total`)
- $`T_s`$ and $`P_s`$: temperature in 100 kelvins and pressure in megapascals (`temperature` and `pressure`)
- $`y_s \in \{0, 1\}`$: 1 if a switch sends its inlet to stream $`s`$ (`choose`)
- $`z_u \ge 0`$: size of the unit, which decides its cost (`size`). It is the heat of a heater or cooler, the power of a compressor, the volume of a reactor, the number of trays of a column or absorber, or the amount that enters a membrane.

**Objective**

```math
\max \quad 510 \Big( \sum_{s \in S} p_s F_s + \sum_{s \in B} \sum_{c \in C} q_c f_{sc} \Big) - \sum_{u \in U} \left( a_u y_{s(u)} + b_u z_u \right) - 22.5
```

The first part is the value of the products minus the cost of the feeds. The plant runs for 510,000 minutes a year, and the objective is in 1,000 dollars. The gas streams $`B`$ leave the plant and are burned, and $`q_c`$ is their value (`fuel_price`). A unit costs a fixed amount $`a_u`$ if its branch $`s(u)`$ is used, and $`b_u`$ for its size. Electricity, and the cooling of the second reactor, are added in the same way.

**All units**

What enters a unit also leaves it, except in a reactor:

```math
\sum_{s \in I_u} f_{sc} = \sum_{s \in O_u} f_{sc}
```

In most units, all streams have the same pressure, and in many also the same temperature. In a mixer, the heat $`k_s F_s T_s`$ of the inlets adds up, where $`k_s`$ is the heat capacity of a stream. The source estimates it from a typical composition, so it is a constant.

**Switches and junctions**

- One outlet of a switch is open, and only that one can be used: $`\sum_{s \in O_u} y_s = 1`$ and $`F_s \le 50 y_s`$.
- A junction takes the temperature of the branch that is used. If inlet $`s`$ comes from the switch outlet $`r`$, its outlet $`o`$ has $`T_s - 7 (1 - y_r) \le T_o \le T_s + 7 (1 - y_r)`$. The same holds for the pressure, with 4.

**Kinds of units**

- **Reactor:** the conversion $`x`$ is the part of the toluene that reacts, and $`\sigma`$ is the part of it that ends as benzene. With the inlet $`s`$, the average temperature $`\bar{T}`$ and the volume $`z`$, they are

  ```math
  (1 - x) \left( 1 + 0.372 \cdot 6.3 \cdot 10^{10} \, e^{-26167 / (100 \bar{T})} \, z \, \frac{\sqrt{f_{s,\text{toluene}} / 60}}{(F_s / 60)^{1.5}} \right)^2 = 1, \qquad 1 - \sigma = \frac{0.0036}{(1 - x)^{1.544}}
  ```

- **Flash:** a part of each component becomes gas. How the parts compare depends on the vapor pressures, which follow from the temperature by the Antoine equation. The pressure is the one at which the remaining liquid boils (Raoult).
- **Column:** the equations of Underwood and Fenske give the least reflux ratio and the least number of trays. They depend on the volatility, which is the ratio of two vapor pressures. The column gets four times as many trays, because it needs twice the least number, and each tray only works half as well as an ideal one.
- **Membrane:** the amount of hydrogen and methane that passes grows with the area and the difference of the partial pressures.
- **Absorber:** the Kremser equation says how much benzene is left after a number of trays.
- **Compressor and valve:** the temperature changes with the pressure as $`P^{0.3 / 1.3}`$.
- **Heat exchanger:** it is a heater for one stream and a cooler for another one. Their temperatures differ by at least 25 kelvins at both ends.

**Requirements**

The plant makes 2.08 kmol of product per minute with at least 99.97 % benzene. In a reactor, there must be five times as much hydrogen as benzene, toluene and diphenyl, and at least half of the gas that goes back must be hydrogen.

**Differences from the source**

- The source has no heat capacity for the streams 23, 61 and 73, so GAMS uses 0. The heat before or after two heaters is then wrong. We use the compositions of the streams 22 and 62, which are the same gas or liquid. The best solution we found doesn't use these streams, so its profit is the same with both. The best plant with an absorber gets 5,195. With the source's model it gets 5,693.
- In a column, we send all components that are lighter than the light key to the top. The source only does this for the next lighter one.
- We leave out some limits of the source. For example, it allows a flow of only 10 in some streams, such as those of the absorber, and the liquid of the toluene flash (stream 41) has at least 383 kelvins. These limits don't change the best profit.

Like the source, the code adds 0.0001 to some flows that stand in a denominator, a logarithm or a root, so that units without a flow cause no errors.

**Several starts**

The model is nonconvex, and SBB only looks for local optima. Some starts end at a slightly lower profit, for example with an absorber that is built but not used. The code therefore starts from five random sets of temperatures.

## Run it

```bash
uv run python minlplib/toluene_hydrodealkylation/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py) and in the folder [data](data).

## Results

SBB, GAMSPy's default solver for this model, found a solution but can't prove that it is optimal.

| Instance | Variables | Constraints | Profit | Reference value | Type |
|---|---|---|---|---|---|
| `hda` | 694 | 690 | 5,964.53 | 5,964.53 [1] | Published |

MINLPLib minimizes the negative of the profit, so its value is -5,964.53. The page of the instance lists a bound by BARON that is equal to it, so the solution is a global optimum of the source's model.

The best plant makes a profit of 5.96 million dollars a year. It takes the hydrogen as it is, uses the reactor that gets hot and separates the liquid with three columns. The gas goes back to the reactor without an absorber, and a membrane recovers hydrogen from the part that is burned.

We also fixed the choices to each possible combination, and found nothing better. Changing one choice of the best plant gives these profits:

| Change | Profit |
|---|---|
| Clean the hydrogen feed with a membrane | 5,800 |
| Use the reactor that is cooled | 5,763 |
| Use a flash to remove the diphenyl | 5,671 |
| Wash the gas in an absorber | 5,195 |
| Burn the gas without recovering hydrogen | 4,818 |
| Remove the gas from the liquid with a flash | none found |

The solver found no solution for any plant with the flash at low pressure, also not from several starts.

## Source

- **Problem:** Kocis and Grossmann [2]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`hda`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_hda.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers and the list of connections are used here, and the model is written from the problem definition. The names of the units are ours.

References:

1. MINLPLib, instance [`hda`](https://www.minlplib.org/hda.html).
2. G. R. Kocis and I. E. Grossmann, "Computational Experience with DICOPT Solving MINLP Problems in Process Synthesis", *Computers and Chemical Engineering* 13, 3 (1989), pages 307-315.
