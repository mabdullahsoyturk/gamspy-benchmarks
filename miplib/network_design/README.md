# Capacitated network design with link modules

A telephone network must carry a demand between each pair of nodes. Links have no capacity at the start. It comes in modules, and each link has a list of modules with a capacity and a cost. A demand can use several ways through the network at the same time. Choose the modules and the ways so that the total cost is as small as possible.

This is one of the problems in SNDlib, a library for the design of telecommunication networks [1].

## Formulation

All flow that starts at the same node is one commodity. This makes the model much smaller than one commodity for each pair, and it changes nothing about the solutions.

**Sets**

- $`N`$: nodes
- $`S \subset N`$: nodes that send something (`source`)
- $`E`$: links. $`A`$ has both directions $`(e, i, j)`$ of each link $`e`$ (`a`).
- $`K_e`$: modules for the link (`can`)

**Parameters**

- $`d_{si}`$: demand from $`s`$ to $`i`$ (`demand`)
- $`r_e`$: cost for each unit of flow (`routing`)
- $`u_{ek}`$ and $`c_{ek}`$: capacity and cost of the module (`capacity` and `cost`)

**Variables**

- $`f_{seij} \ge 0`$: flow that comes from $`s`$, on link $`e`$ from $`i`$ to $`j`$ (`flow`)
- $`y_{ek} \in \{0, 1, 2, \dots\}`$: number of modules on the link (`install`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{e} \sum_{k \in K_e} c_{ek} y_{ek} + \sum_{s \in S} \sum_{(e,i,j) \in A} r_e f_{seij} \\
\text{s.t.} \quad & \sum_{(e,j,i) \in A} f_{seji} - \sum_{(e,i,j) \in A} f_{seij} = d_{si} && \forall s \in S,\ i \ne s \\
& \sum_{s \in S} \sum_{(e,i,j) \in A} f_{seij} \le \sum_{k \in K_e} u_{ek} y_{ek} && \forall e \\
& \sum_{k \in K_e} y_{ek} \le 1 && \forall e \quad \text{(only for UUE)}
\end{aligned}
```

The constraints say, in order:

1. Each node gets its demand from each source.
2. The flow in both directions together fits the capacity of the link.
3. In some instances, a link can have only one module.

## The variants

The letters after the name of the network say which rules the instance has. For our two variants, the first `U` says that demands have no direction, and the second one that links have none.

- `UUM`: a link can have any number of modules of each kind.
- `UUE`: a link can have at most one module of its list.

Both variants allow all ways, and a demand can be split. No link may fail. The paper of SNDlib defines the letters [1, section 2.2].

## Run it

```bash
uv run python miplib/network_design/gamspy_model.py              # pdh-UUM
uv run python miplib/network_design/gamspy_model.py ta1-UUM
uv run python miplib/network_design/gamspy_model.py cost266-UUE
```

The code downloads the instances when they are first used. `pdh` and `polska` fit the demo license. The two instances of MIPLIB need a full license.

## Results

CPLEX proved the results for the small networks. The other two stopped at a time limit of 15 minutes.

| Instance | Nodes | Links | Variables | Constraints | Cost | Lower bound | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `pdh-UUM` | 11 | 34 | 782 | 134 | 10,903,843 | 10,903,843 | 10,903,843 | Proven |
| `pdh-UUE` | 11 | 34 | 782 | 168 | 11,114,202 | 11,114,202 | 11,114,202 | Proven |
| `polska-UUM` | 12 | 18 | 432 | 139 | 23,619 | 23,619 | 23,619 | Proven |
| `ta1-UUM` | 24 | 55 | 2,695 | 492 | 7,518,328.20 | 6,793,661.81 | 7,518,328.20 [2] | Published |
| `cost266-UUE` | 37 | 57 | 4,389 | 1,446 | 25,322,355.78 | 23,923,577.71 | 25,148,940.56 [3] | Published |

The variants ignore the fixed cost that each link has in `polska`. SNDlib also has networks with links that have capacity at the start. The code stops with an error for them.

For `cost266-UUE`, our solution costs 0.7% more than the published one. With the modules of the published solution, our model gives exactly the published value.

## Source

- **Problem and data:** [SNDlib](https://sndlib.put.poznan.pl/) [1]. The site states no license, so the data is not in this repo. [instances.csv](instances.csv) has the links to the networks.

References:

1. S. Orlowski, R. Wessäly, M. Pióro and A. Tomaszewski, "SNDlib 1.0 - Survivable Network Design Library", *Networks* 55(3) (2010), pp. 276-286.
2. MIPLIB 2017, instance [`ta1-UUM`](https://miplib.zib.de/instance_details_ta1-UUM.html).
3. MIPLIB 2017, instance [`cost266-UUE`](https://miplib.zib.de/instance_details_cost266-UUE.html).
