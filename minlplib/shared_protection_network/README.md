# Telecommunication network design with shared protection

A network must carry demands between its nodes. Each demand gets a working path and a backup path without a common link. If a link fails, all demands with this link in their working path use their backup paths. Only one link fails at a time, so two backup paths can share capacity if their working paths never fail together. Choose the paths and the capacities with the smallest cost.

The data is the instance `pacbell` of Belotti [1]. MINLPLib has it as `telecomsp_pacbell`, but with a mistake (see below).

## Formulation

**Sets**

- $`q \in Q`$: demands
- $`e \in E`$: links
- $`a \in A`$: directions of the links, so there are two for each link
- $`o \in O_q`$: pairs of a working path and a backup path for demand $`q`$ that have no common link. $`O`$ has the pairs of all demands.

**Parameters**

- $`d_o`$: amount of the demand (`traffic`)
- $`c_a`$: cost of a unit of capacity (`cost`)
- $`w_{oa}, b_{oa}`$: 1 if the working path or the backup path uses the direction $`a`$ (`working` and `backup`)
- $`f_{oe}`$: 1 if the working path uses the link $`e`$ in any direction (`broken`)

**Variables**

- $`x_o \in \{0, 1\}`$: 1 if the pair is chosen (`choose`)
- $`y_a \ge 0`$: capacity (`capacity`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{a \in A} c_a y_a \\
\text{s.t.} \quad & \sum_{o \in O_q} x_o = 1 && \forall q \in Q \\
& \sum_{o \in O} d_o \left( w_{oa} + b_{oa} f_{oe} \right) x_o \le y_a && \forall a \in A,\ e \in E
\end{aligned}
```

The second constraint looks at each link that can fail. The capacity must be enough for all working paths and for the backup paths that are needed after this failure. As in the source, a working path keeps its capacity when it is broken.

The models in the source decide for each demand and link if the path uses it, so they must multiply two decisions. The network is small enough to list all pairs of paths. There are only 3,532, and the model becomes linear.

## Run it

```bash
uv run python minlplib/shared_protection_network/gamspy_model.py
```

It needs a full license, because it has more than 2,000 variables. The numbers are in the folder [data](data), so there is no `instances.csv`.

## Results

| Instance | Nodes | Links | Demands | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `pacbell` | 15 | 21 | 42 | 3,574 | 924 | 353,410 | 353,410 [1] | Published |

CPLEX proves that the solution is optimal.

**The value in MINLPLib is too low.** It is 310,340 for `telecomsp_pacbell` [2]. This instance comes from the nonlinear model of the source, `spn-pacbell.mod`. There, a failed link only breaks the working paths that use it in one of its two directions. The paths in the other direction get no capacity for their backup. The two linear models of the source count both directions, and so do we.

If we make the same mistake in our model, we get exactly 310,340. A test checks this. It also checks that the network from this model costs more than 353,410 when all backup paths get enough capacity.

MINLPLib has a second instance, `telecomsp_njlata`. It isn't included, because it has 290,488 pairs of paths.

## Source

- **Problem and data:** Belotti [1]. The numbers are from the file `sp1-pacbell.mod`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.

References:

1. P. Belotti, "Design of Telecommunication Networks with Shared Protection", [minlp.org, problem 51](https://www.minlp.org/library/problem/index.php?i=51) (2009).
2. MINLPLib, instance [`telecomsp_pacbell`](https://www.minlplib.org/telecomsp_pacbell.html).
