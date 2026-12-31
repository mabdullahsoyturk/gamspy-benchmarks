# Strengthening roads before an earthquake

An earthquake can destroy the roads and bridges that people need to reach hospitals. A city can make some links of its road network stronger, but the budget isn't enough for all of them. Each link survives with a known probability, and a stronger link survives for sure. For some pairs of districts, people take the shortest way that is still there. If no way is left, the pair has a fixed penalty. Choose the links so that the expected travel cost of all pairs together is as small as possible.

S. Peeta and others wrote this problem for the main roads of Istanbul [1]. U.-U. Haus and others solved it exactly with decision diagrams, and submitted it to MIPLIB [2, 3].

## Decision diagrams

The network has 25 links that matter, so there are $`2^{25}`$ cases for what survives. But many cases lead to the same shortest way. A decision diagram joins them. Its first node asks if one link survives, and each answer leads to a node with the next question. If the remaining questions are the same after different answers, both answers lead to the same node. At the end, the length of the way is known.

`make_diagram` builds one diagram for each pair. It starts with all paths between the two districts, and asks about a link of the shortest path that is still possible. All five diagrams together have 629 nodes.

## Formulation

**Sets**

- $`E`$: links
- $`V`$: nodes of all diagrams. $`V^0`$ has the first node of each one (`start`).
- $`A`$: pairs $`(v, e)`$ for which node $`v`$ asks about link $`e`$ (`ask`). The nodes without a question are the ends.
- $`I`$ and $`B`$: pairs $`(v, w)`$ for which $`w`$ is the next node after $`v`$ if the link is intact, or broken (`intact` and `broken`)

**Parameters**

- $`c_e`$: cost to strengthen the link (`cost`)
- $`p_e`$: probability that the link survives without this (`survival`)
- $`l_v`$: length of the shortest way at an end of the diagram, or the penalty. It is 0 for the other nodes (`travel`).
- $`C`$: budget

**Variables**

- $`y_e \in \{0, 1\}`$: 1 if the link is strengthened (`strengthen`)
- $`r_v \ge 0`$: probability to reach the node (`reach`)
- $`s_v \ge 0`$: the same if the link of the node is strengthened, and 0 otherwise (`safe`)

**Model**

Here, $`e(v)`$ is the link of node $`v`$.

```math
\begin{aligned}
\min \quad & \sum_{v} l_v r_v \\
\text{s.t.} \quad & \sum_{e} c_e y_e \le C \\
& r_v = [v \in V^0] + \sum_{(w, v) \in I} \left( p_{e(w)} r_w + (1 - p_{e(w)}) s_w \right) + \sum_{(w, v) \in B} (1 - p_{e(w)}) (r_w - s_w) && \forall v \\
& s_v \le r_v && \forall (v, e) \in A \\
& s_v \le y_e && \forall (v, e) \in A
\end{aligned}
```

The constraints say, in order:

1. The cost must fit the budget.
2. The first node is always reached. The other ones are reached from the nodes before them. If a link is strengthened, then $`s_w = r_w`$, and only the answer "intact" is possible.
3. The last two constraints limit $`s_v`$. The model wants it to be large, because an intact link never makes the way longer.

## Run it

```bash
uv run python miplib/road_strengthening/gamspy_model.py         # all five pairs
uv run python miplib/road_strengthening/gamspy_model.py 9-7     # only one pair
```

The model fits the demo license.

## Results

The budget is 1,164 and the penalty is 120. CPLEX proved the results.

| Instance | Paths | Variables | Constraints | Expected travel cost | Reference value | Type |
|---|---|---|---|---|---|---|
| `all` (`istanbul-no-cutoff`) | 72 | 1,206 | 1,734 | 204.0817 | 204.08170701 [3] | Published |

The links 10, 17, 21, 22, 23 and 25 are strengthened.

- The value in MIPLIB belongs to all 72 paths. The authors of the first paper only use some of the paths, so their values are larger. For example, they count a pair as cut off if only very long ways are left.
- A calculation with exact fractions gives 204.0817492 for our links, the same as the model. The reference is 0.00004 lower. MIPLIB says that the integer variables of its solution are up to 0.0000037 away from integers, and this can explain it.

## Source

- **Problem and data:** tables and map in the paper of S. Peeta and others [1]. The numbers are facts from this paper, and they are in [data_loader.py](data_loader.py). We found no license for them. There is no `instances.csv`, because there is no file to download.

References:

1. S. Peeta, F. S. Salman, D. Gunnec and K. Viswanath, "Pre-disaster investment decisions for strengthening a highway network", *Computers & Operations Research* 37(10) (2010), pp. 1708-1719.
2. U.-U. Haus, C. Michini and M. Laumanns, "Scenario aggregation using binary decision diagrams for stochastic programs with endogenous uncertainty", [arXiv 1701.04055](https://arxiv.org/abs/1701.04055), 2017.
3. MIPLIB 2017, instance [`istanbul-no-cutoff`](https://miplib.zib.de/instance_details_istanbul-no-cutoff.html).
