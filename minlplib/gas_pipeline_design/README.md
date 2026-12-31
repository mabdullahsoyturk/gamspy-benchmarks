# Gas pipeline design with compressors

A pipeline takes gas from one place to two others. It starts as one line, the trunk, and then splits into two branches. Gas loses pressure on its way, and compressors can raise it again. Thick pipes lose less pressure but are expensive. Choose the lengths and diameters of the pipe segments and the places of the compressors, so that the yearly cost is as low as possible.

This is the problem of the instance `gasnet` of MINLPLib [1]. It is from a book by Edgar, Himmelblau and Lasdon [2].

## Formulation

**Sets**

- $`i, h \in I`$: segments of pipe, three in the trunk and four in each branch. Segment $`i`$ comes after $`h`$ if $`(h, i) \in N`$ (`follows` in the code).
- $`j \in J`$: stations at the start of the segments, where a compressor can be built. $`A_j`$ are the segments that start there (`after`). The two branches start at the same station.
- $`b \in B`$: branches, and $`P_b`$ are the segments from the start of the pipeline to the end of the branch (`path`)

**Parameters**

- $`L_b`$: miles from the start to the end of the branch (`distance`)
- $`q^0 = 600`$ and $`p^0 = 500`$: gas and pressure at the start (`start_flow` and `start_pressure`)
- $`f = 0.005`$: part of the gas that a compressor uses (`fuel`)
- $`\kappa = 871 \cdot 10^{-6}`$: constant for the flow in a pipe (`pipe_factor`)
- $`w = 0.08531 \cdot 520 \cdot 1.26 / 0.26`$ and $`\epsilon = 0.88 \cdot 0.26 / 1.26`$: constants for the power of a compressor, which depend on the temperature and the kind of gas

**Variables**

- $`l_i`$: length in miles, from 2 to 200 (`length`)
- $`d_i`$: diameter in inches, from 4 to 36 in the trunk and to 18 in the branches (`diameter`)
- $`q_i`$: flow in million cubic feet a day, from 200 to 600 (`flow`)
- $`p_i, s_i`$: pressure in psi at the start and the end of the segment, from 200 to 1,000 (`high` and `low`). It is fixed at the ends of the branches, to 600 and 300.
- $`c_j \in [1, 2]`$: pressure after the station divided by the pressure before it (`ratio`)
- $`y_j \in \{0, 1\}`$: 1 if the station has a compressor (`build`)
- $`v_j \ge 0`$: power of the compressor in horsepower (`power`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} 870 \, l_i d_i + \sum_{j \in J} \left( 78 v_j + 10000 y_j \right) \\
\text{s.t.} \quad & l_i q_i^2 = \kappa^2 d_i^{16/3} \left( p_i^2 - s_i^2 \right) && \forall i \in I \\
& \sum_{i \in P_b} l_i = L_b && \forall b \in B \\
& p_i = c_j \, s_h && \forall j \in J, i \in A_j, (h, i) \in N \\
& c_j \le 1 + y_j && \forall j \in J \\
& \sum_{i \in A_j} q_i = (1 - f y_j) \, q_h && \forall j \in J, h \text{ before } j \\
& v_j = w \left( c_j^\epsilon - 1 \right) \sum_{i \in A_j} q_i && \forall j \in J
\end{aligned}
```

At the first station, $`s_h`$ is $`p^0`$ and $`q_h`$ is $`q^0`$.

The objective adds up the pipes, the power and the compressors. The constraints say, in order:

1. The flow in a pipe depends on its length, its diameter and the loss of pressure.
2. Each branch reaches its end.
3. A station raises the pressure by its ratio.
4. Without a compressor, the pressure stays the same.
5. No gas gets lost, except for the part that a compressor uses.
6. The power depends on the ratio and the amount of gas.

As in the source, it isn't given how the gas is split between the branches.

**Difference from the source**

For the station where the pipeline splits, the source has one power equation for each branch, and each uses only the gas of that branch. The power is then too low, and a compressor there forces both branches to carry the same amount. We use all of the gas in one equation. This has no influence on the best known solution, which has no compressor there.

**Several starts**

The model is nonconvex. SBB solves a series of nonconvex problems in which some of the choices are fixed, and only finds local optima of them. It can therefore miss the best solution. The code starts it from 20 random points.

## Run it

```bash
uv run python minlplib/gas_pipeline_design/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

SBB, GAMSPy's default solver for this model, found a solution but can't prove that it is optimal.

| Instance | Variables | Constraints | Cost per year | Reference value | Type |
|---|---|---|---|---|---|
| `gasnet` | 85 | 54 | 6,999,382 | 6,999,382 [1] | Published |

The best lower bound in the list of all instances of MINLPLib is 6,417,617, so better solutions aren't excluded. In a test with 200 random starts, 89 ended at this solution and none at a better one.

The best pipeline has compressors at the start of all three segments of the trunk, and none in the branches:

| Segment | Length (miles) | Diameter (inches) | Pressure at the start | Pressure at the end |
|---|---|---|---|---|
| Trunk 1 | 2.0 | 34.4 | 722 | 718 |
| Trunk 2 | 69.8 | 32.4 | 1,000 | 846 |
| Trunk 3 | 95.2 | 32.4 | 1,000 | 785 |

The first segment is as short as allowed. The first two compressors stand next to each other and raise the pressure together from 500 to 1,000. All pipes of the branches have the largest diameter, 18 inches. In the branch that ends with 300 psi, the segments can be divided in different ways at the same cost.

## Source

- **Problem:** Edgar, Himmelblau and Lasdon [2]. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`gasnet`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_gasnet.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition. The names of the branches, north and south, are ours.

References:

1. MINLPLib, instance [`gasnet`](https://www.minlplib.org/gasnet.html).
2. T. F. Edgar, D. M. Himmelblau and L. S. Lasdon, *Optimization of Chemical Processes*, McGraw Hill (2001).
