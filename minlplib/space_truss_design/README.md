# Space truss design

A truss is a frame of straight bars that carries a load. The bars are only sold in some sizes. Choose the size of each bar so that the truss carries its load and is as light as possible.

These are the instances `space25` and `space25a` of MINLPLib [1], which are two ways to write the same problem. They have 25 bars and are from the MacMINLP collection [2].

## Formulation

**Sets**

- $`b \in B`$: bars
- $`g \in G`$: groups of bars. All bars of a group have the same size. $`g(b)`$ is the group of a bar.
- $`k \in K`$: sizes
- $`j \in J`$: joints that aren't on the ground
- $`a \in \{x, y, z\}`$: axes

**Parameters**

- $`s_k`$: area of a bar with this size (`area` in the code)
- $`\ell_b`$: length of a bar (`length`)
- $`d_{bja}`$: how much longer the bar gets if the joint moves by 1 along the axis (`direction`)
- $`F_{ja}`$: load that pulls at a joint (`load_force`)
- $`\overline{u}_{ja}`$: how far a joint may move (`most_shift`)
- $`E`$: stiffness of the material, called Young's modulus (`data.stiffness`)
- $`\sigma`$: most stress, which is the force for each unit of area (`data.most_stress`)
- $`\rho`$: weight of the material for each unit of volume (`data.density`)

**Variables**

- $`z_{gk} \in \{0, 1\}`$: 1 if the bars of the group have this size (`choose`)
- $`A_g`$: area of the bars of a group (`size`)
- $`q_b`$: force in a bar (`pull`). It is negative if the bar is pushed together.
- $`u_{ja}`$: how far a joint moves (`shift`)

**Model**

```math
\begin{aligned}
\min \quad & \rho \sum_{b \in B} \ell_b A_{g(b)} \\
\text{s.t.} \quad & \sum_{k \in K} z_{gk} = 1, \quad A_g = \sum_{k \in K} s_k z_{gk} && \forall g \in G \\
& \sum_{b \in B} d_{bja} q_b = F_{ja} && \forall j \in J,\ a \in \{x, y, z\} \\
& \frac{\ell_b}{E} q_b = A_{g(b)} \sum_{j,a} d_{bja} u_{ja} && \forall b \in B \\
& -\frac{\sigma}{E} \ell_b \le \sum_{j,a} d_{bja} u_{ja} \le \frac{\sigma}{E} \ell_b && \forall b \in B \\
& -\overline{u}_{ja} \le u_{ja} \le \overline{u}_{ja} && \text{if } \overline{u}_{ja} \text{ is given}
\end{aligned}
```

The constraints say, in order:

1. Each group has one size.
2. The forces in the bars hold the load at each joint.
3. The force in a bar depends on its size and on how much longer or shorter it gets.
4. The stress isn't too high. The source limits the force instead, which is the same. In our solution, the stress is far below the limit.
5. The two joints at the top may only move a little to the side.

The model is nonconvex, because the third constraint multiplies the size and the movement. The solver looks for local optima. In a test, 14 different starts all gave the same weight. SBB stops after 1,000 nodes by default, which isn't always enough, so the code allows more.

## Run it

```bash
uv run python minlplib/space_truss_design/gamspy_model.py
```

It fits the demo license.

There is only one set of data, so there is no `instances.csv`. The bars are in [data/bars.csv](data/bars.csv), and the other numbers are in [data_loader.py](data_loader.py).

## Results

SBB, GAMSPy's default solver for this model, found a solution but can't prove that it is optimal.

| Instance | Variables | Constraints | Weight | Reference value | Type |
|---|---|---|---|---|---|
| `space25`, `space25a` | 291 | 109 | 484.329 | 484.329 [1] | Published |

The weight is in pounds. The lower bounds on MINLPLib are 121.83 for `space25` and 142.32 for `space25a`.

The test works out how the truss moves under its load from the sizes alone, and gets the same movement as the model.

MINLPLib also has `space960`, a truss with 960 bars, which isn't included here.

## Source

- **Problem and data:** [`space-25.mod`](https://www.mcs.anl.gov/~leyffer/MacMINLP/problems/space-25.mod) and [`space-25.dat`](https://www.mcs.anl.gov/~leyffer/MacMINLP/problems/space-25.dat) of MacMINLP [2], which states no license. They are from a GAMS file by F. Tin-Loi. We only use the numbers and the definition of the problem.

References:

1. MINLPLib, instances [`space25`](https://www.minlplib.org/space25.html) and [`space25a`](https://www.minlplib.org/space25a.html).
2. S. Leyffer, [*MacMINLP: AMPL Collection of Mixed Integer Nonlinear Programs*](https://www.mcs.anl.gov/~leyffer/MacMINLP/).
