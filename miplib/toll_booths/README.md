# Minimum number of toll booths

Drivers choose the cheapest way for themselves. That isn't always good for everybody, because too many drivers on the same road cause traffic jams. A planner knows the best traffic, which has the smallest travel time for all drivers together. Tolls on some roads can make the drivers choose exactly this traffic. Find such tolls with the fewest toll booths.

L. Bai and P. A. Rubin solved this problem, and Rubin submitted it to MIPLIB [1, 2, 3].

## Formulation

The best traffic is not a decision here, because the data has it. The drivers with the same start are a group. A road that a group uses in the best traffic must be on a cheapest way from its start.

**Sets**

- $`N`$: nodes of the road network
- $`A`$: roads $`(i, j)`$ from node $`i`$ to node $`j`$
- $`K`$: groups of drivers
- $`U`$: triples $`(k, i, j)`$ for which group $`k`$ uses the road in the best traffic (`used`). Flows up to 0.001 are errors of rounding and don't count.

**Parameters**

- $`d_{ij}`$: travel time on the road in the best traffic (`delay`)
- $`\varepsilon_{kij}`$: extra cost that the group accepts on a road (`tolerance`). It is mostly 0. The source calls it a relaxation. Without it, no tolls work for Stockholm.
- $`M`$: highest possible toll (`highest_toll`)

**Variables**

- $`y_{ij} \in \{0, 1\}`$: 1 if the road has a toll booth (`booth`)
- $`t_{ij} \ge 0`$: toll on the road, in units of travel time (`toll`)
- $`c_{ki}`$: lowest cost for the group to reach the node (`cost`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i,j) \in A} y_{ij} \\
\text{s.t.} \quad & c_{kj} \le c_{ki} + d_{ij} + t_{ij} && \forall k,\ (i, j) \in A \\
& c_{kj} \ge c_{ki} + d_{ij} + t_{ij} - \varepsilon_{kij} && \forall (k, i, j) \in U \\
& t_{ij} \le M y_{ij} && \forall (i, j) \in A
\end{aligned}
```

The constraints say, in order:

1. No road makes a node cheaper than its lowest cost.
2. A used road is on a cheapest way, up to the tolerance.
3. Only a road with a toll booth has a toll.

If the tolerance is 0, the first two constraints are one equation in the code. With this, Sioux Falls fits the demo license. Only differences of the costs matter, so the cost at the start of a group is free.

## Run it

```bash
uv run python miplib/toll_booths/gamspy_model.py              # siouxfalls
uv run python miplib/toll_booths/gamspy_model.py hull
uv run python miplib/toll_booths/gamspy_model.py stockholm
```

The code downloads the instances when they are first used. The other two need a full license.

## Results

CPLEX proved the result for Sioux Falls. The other two stopped at a time limit.

| Instance | Nodes | Roads | Groups | Variables | Constraints | Toll booths | Lower bound | Reference value | Type |
|---|---|---|---|---|---|---|---|---|---|
| `siouxfalls` | 24 | 76 | 24 | 728 | 1,900 | 32 | 32 | 32 [3] | Published |
| `hull` | 446 | 798 | 16 | 8,732 | 13,598 | 42 | 37 | 39 [3] | Published |
| `stockholm` | 416 | 962 | 45 | 20,644 | 45,227 | 154 | 49 | 120 [2] | Published |

For `hull`, we had 15 minutes and didn't find the solution with 39 booths. For `stockholm`, we had one minute. Its value is the best known one, and MIPLIB lists it as open.

## Source

- **Problem and data:** the [submission](https://miplib2010.zib.de/contrib/submission2010/paul_rubin/) of P. A. Rubin to MIPLIB [3]. It states no license, so the data is not in this repo. [instances.csv](instances.csv) lists the instances.

References:

1. L. Bai and P. A. Rubin, "Combinatorial Benders cuts for the minimum tollbooth problem", *Operations Research* 57(6) (2009), pp. 1510-1522.
2. MIPLIB 2017, instance [`stockholm`](https://miplib.zib.de/instance_details_stockholm.html).
3. P. A. Rubin, model `mintb.zpl`, its data and its description, 2010. They are on the page of the submission.
