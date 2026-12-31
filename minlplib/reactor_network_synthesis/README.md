# Reactor network synthesis

Some liquids flow into a plant and react with each other in stirred reactors. A stirred reactor has the same mixture everywhere, and this mixture flows out. Up to five reactors can be connected in any way. Choose their sizes, their temperatures and the flows between them so that the plant makes as much as possible of the wanted product.

These are three instances of MINLPLib [1]:

- **`ex8_3_2`:** A turns into B, B turns into C, and two A turn into D. The product is B, so the reactions must stop at the right time.
- **`ex8_3_9`:** A and B turn into two B. The product is B, and the reactors have a volume of 100 together.
- **`ex8_3_13`:** A and B turn into C or into D. The product is C. Each reactor has its own temperature, and its volume costs money.

## Formulation

**Sets**

- $`i \in I`$: components of the mixture
- $`j \in J`$: reactions
- $`f \in F`$: feeds, which are the liquids that flow into the plant
- $`q, r \in R`$: reactors

**Parameters**

- $`F_f`$: flow of the feed (`feed_flow` in the code)
- $`C_{fi}`$: concentration of the component in the feed (`feed_concentration`)
- $`k_j, E_j`$: speed factor and activation energy of the reaction (`factor` and `activation_energy`)
- $`\nu_{ij}`$: molecules made in the reaction, negative if they are used (`change`)
- $`\alpha_{ij}`$: exponent of the concentration in the speed of the reaction (`exponent`)
- $`g`$: gas constant (`GAS_CONSTANT`)
- $`P`$: wanted component (`data.product`)
- $`p, w`$: value of the product and cost of the volume (`data.product_value` and `data.volume_cost`)

**Variables**, all $`\ge 0`$

- $`x_{fr}`$: flow from a feed to a reactor (`into`)
- $`y_{qr}`$: flow from one reactor to another (`between`)
- $`z_r`$: flow from a reactor to the product (`out`)
- $`u_r`$: flow through a reactor (`through`)
- $`V_r`$: volume of a reactor (`volume`)
- $`c_{ri}`$: concentration of the component in the reactor (`concentration`)
- $`s_{rj}`$: speed of the reaction in the reactor (`speed`)
- $`300 \le T_r \le 800`$: temperature of the reactor, only in `ex8_3_13` (`temperature`)

**Model**

```math
\begin{aligned}
\max \quad & p \frac{\sum_{r \in R} z_r c_{rP}}{\sum_{f \in F} F_f} - w \sum_{r \in R} V_r \\
\text{s.t.} \quad & \sum_{r \in R} x_{fr} = F_f && \forall f \in F \\
& u_r = \sum_{f \in F} x_{fr} + \sum_{q \in R} y_{qr} && \forall r \in R \\
& u_r = \sum_{q \in R} y_{rq} + z_r && \forall r \in R \\
& \sum_{f \in F} C_{fi} x_{fr} + \sum_{q \in R} c_{qi} y_{qr} + V_r \sum_{j \in J} \nu_{ij} s_{rj} = c_{ri} u_r && \forall r \in R, i \in I \\
& s_{rj} = k_j e^{-E_j / (g T_r)} \prod_{i \in I} c_{ri}^{\alpha_{ij}} && \forall r \in R, j \in J \\
& \sum_{r \in R} V_r = 100 && \text{(if it is given)}
\end{aligned}
```

The constraints say, in order:

1. All of the feed goes into the reactors.
2. This is everything that flows into a reactor.
3. All of it also flows out, to other reactors or to the product.
4. What flows into a reactor or is made there also flows out.
5. This is the speed of a reaction. It grows with the temperature and with the concentrations. If the temperature isn't given, its part is left out.
6. The volume of all reactors is given in one instance.

The first part of the objective is the concentration of the product after all flows are mixed. All flows have a limit of 1,000, and a reactor has a limit of 10,000. The source also allows a flow from a reactor back into itself. This has no effect, because everything in the reactor is mixed, so we leave it out. The source also has limits for the concentrations and the speeds. We leave them out too, because they have no effect on the best solutions.

The model has local optima. So the code solves it from 100 starts and keeps the best solution. In a start, the reactors are in a row, and each one gets a random share of each feed.

## Run it

```bash
uv run python minlplib/reactor_network_synthesis/gamspy_model.py            # ex8_3_9
uv run python minlplib/reactor_network_synthesis/gamspy_model.py ex8_3_13
```

All three fit the demo license. The numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

The solver is CONOPT, GAMSPy's default for this model.

| Instance | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| `ex8_3_2` | 80 | 46 | 0.412330 | 0.412330 [1] | Published |
| `ex8_3_9` | 60 | 27 | 0.763002 | 0.763002 [1] | Published |
| `ex8_3_13` | 85 | 42 | 43.089478 | 43.089478 [1] | Published |

The references are the best known values. The one for `ex8_3_13` is proven, because MINLPLib lists a bound that is equal to it. MINLPLib minimizes, so its values have the other sign.

In all three solutions, the five reactors are in a row, and the product comes from the last one. In `ex8_3_13`, all of A goes into the first reactor, but B is spread over all five, and all reactors are as hot as allowed.

MINLPLib has more instances of this problem, such as `ex8_3_1` with a heat balance. We only include these three.

## Source

- **Problem:** Schweiger and Floudas [2] and chapter 8 of the handbook [3]. We had no access to them, so the problem definition is the description and the equations in the files below.
- **Data:** the test problems [`ex8.3.2`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter8/ex8.3.2.gms), [`ex8.3.9`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter8/ex8.3.9.gms) and [`ex8.3.13`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter8/ex8.3.13.gms) of the handbook, in the Internet Archive. They state no license. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instances [`ex8_3_2`](https://www.minlplib.org/ex8_3_2.html), [`ex8_3_9`](https://www.minlplib.org/ex8_3_9.html) and [`ex8_3_13`](https://www.minlplib.org/ex8_3_13.html).
2. C. A. Schweiger and C. A. Floudas, "Optimization Framework for the Synthesis of Chemical Reactor Networks", *Industrial and Engineering Chemistry Research* 38, 3 (1999), pages 744-766.
3. C. A. Floudas and others, *Handbook of Test Problems in Local and Global Optimization*, Kluwer (1999).
