# Nonlinear network design

A network has nodes with a supply or a demand, and arcs that can be opened. An open arc has a fixed cost, a cost for each unit of flow, and a cost for the square of the flow. Decide which arcs to open and the flow on them so that all demands are met at the least cost.

This problem is also in MINLPLib, as the instances `nd_netgen` [1]. It is from Frangioni and others [2].

## Formulation

**Sets**

- $`I`$: nodes
- $`A`$: arcs. $`A^+_i`$ are the ones that start at node $`i`$ (`leaves` in the code), and $`A^-_i`$ the ones that end there (`enters`).

**Parameters**

- $`b_i`$: supply of a node, negative for a demand (`supply`)
- $`u_a`$: capacity of an arc (`capacity`)
- $`f_a`$: cost of an open arc (`fixed_cost`)
- $`c_a`$: cost of a unit of flow (`unit_cost`)
- $`q_a`$: cost of the square of the flow (`square_cost`)

**Variables**

- $`y_a \in \{0, 1\}`$: 1 if an arc is open (`use`)
- $`x_a \ge 0`$: flow on an arc (`flow`)
- $`z_a \ge 0`$: square of the flow (`square`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{a \in A} (f_a y_a + c_a x_a + q_a z_a) \\
\text{s.t.} \quad & \sum_{a \in A^+_i} x_a - \sum_{a \in A^-_i} x_a = b_i && \forall i \\
& x_a \le u_a y_a && \forall a \\
& x_a^2 \le z_a y_a && \forall a
\end{aligned}
```

The constraints say, in order:

1. The flow out of a node minus the flow into it is its supply.
2. Only open arcs have a flow, up to their capacity.
3. $`z_a`$ is at least the square of the flow.

The last constraint would also be correct without $`y_a`$. But with it, the relaxation is much tighter: if an arc is half open, the square of its flow counts twice. This is the perspective reformulation [2].

## Run it

```bash
uv run python minlplib/nonlinear_network_design/gamspy_model.py                         # example
uv run python minlplib/nonlinear_network_design/gamspy_model.py netgen-1000-3-1-b-b-s
uv run python minlplib/nonlinear_network_design/gamspy_model.py netgen-3000-1-1-b-b-ns
```

`example` fits the demo license, and all other instances need a full license. We made up `example`, a small network with 10 nodes, in the files [example.dmx](data/example.dmx) and [example.qfc](data/example.qfc). The code downloads the others when they are first used.

## Results

CPLEX proved that these solutions are optimal, with a relative gap of at most 0.01%.

| Instance | Nodes | Arcs | Open arcs | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `example` | 10 | 25 | 7 | 75 | 60 | 1,106.95 | 1,106.95 | Proven |
| `netgen-1000-3-1-b-b-s` | 52 | 1,000 | 241 | 3,000 | 2,052 | 99,669 | 99,669 | Proven |
| `netgen-3000-1-1-b-b-ns` | 155 | 3,000 | 572 | 9,000 | 6,155 | 495,038 | 495,029 [1] | Published |
| `netgen-2000-2-5-a-a-ns` | 89 | 2,000 | 894 | 6,000 | 4,090 | 884,267,890 | 884,268,627 [1] | Published |

For `netgen-2000-2-5-a-a-ns`, our solution is slightly better than the best one on MINLPLib.

In 35 of the 360 instances of the collection, some arcs end in a node 0 that isn't one of the nodes. Nothing can flow there, because no arc leaves it and it has no demand. The model has a constraint for this node, too. In 18 other instances, the sum of all supplies is one unit more or less than the sum of all demands. So they have no solution.

## Source

- **Problem and data:** the [collection](https://commalab.di.unipi.it/datasets/mcf/) of CommaLAB at the University of Pisa [2]. We found no license for it. The networks were made with the generator NETGEN.

References:

1. MINLPLib, instances [`nd_netgen-3000-1-1-b-b-ns_7`](https://www.minlplib.org/nd_netgen-3000-1-1-b-b-ns_7.html) and [`nd_netgen-2000-2-5-a-a-ns_7`](https://www.minlplib.org/nd_netgen-2000-2-5-a-a-ns_7.html).
2. A. Frangioni, C. Gentile, E. Grande and A. Pacifici, "Projected perspective reformulations with applications in design problems", *Operations Research* 59 (2011), 1225–1232.
