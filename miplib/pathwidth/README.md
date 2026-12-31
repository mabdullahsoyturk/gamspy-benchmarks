# Pathwidth of a graph

Add the vertices of a graph one by one. A vertex is open if it is already there, but one of its neighbors isn't. Find an order in which the largest number of open vertices is as small as possible. This number is the pathwidth of the graph.

The pathwidth says how much a graph is like a path: a path has pathwidth 1. It is never smaller than the [treewidth](../treewidth/README.md). A. Koster submitted the graph `myciel4` to MIPLIB [1].

## Formulation

**Sets**

- $`V`$: vertices
- $`N_i \subseteq V`$: neighbors of vertex $`i`$ (`neighbor` in the code)
- $`T = \{1, \dots, |V| - 1\}`$: steps. After the last vertex, nothing is open, so this step isn't needed.

**Variables**

- $`x_{it} \in \{0, 1\}`$: 1 if the vertex is one of the first $`t`$ (`inside`)
- $`y_{it} \in \{0, 1\}`$: 1 if the vertex is open after step $`t`$ (`is_open`)
- $`w \ge 0`$: pathwidth (`width`)

**Model**

```math
\begin{aligned}
\min \quad & w \\
\text{s.t.} \quad & \sum_{i \in V} x_{it} = t && \forall t \\
& x_{it} \ge x_{i,t-1} && \forall i,\ t > 1 \\
& y_{it} \ge x_{it} - x_{jt} && \forall i,\ j \in N_i,\ t \\
& \sum_{i \in V} y_{it} \le w && \forall t
\end{aligned}
```

The constraints say, in order:

1. Each step adds one vertex.
2. A vertex stays there.
3. A vertex is open if it is there and a neighbor isn't.
4. The width is at least the number of open vertices after each step.

The usual definition of the pathwidth has groups of vertices along a path. Both definitions always give the same number [2].

## Run it

```bash
uv run python miplib/pathwidth/gamspy_model.py           # myciel3
uv run python miplib/pathwidth/gamspy_model.py myciel4
```

The instance `myciel3` fits the demo license. `myciel4` has too many constraints for it.

## Results

CPLEX proved both results.

| Instance | Vertices | Edges | Variables | Constraints | Width | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `myciel3` | 11 | 20 | 221 | 519 | 5 | 5 | Computed |
| `myciel4` | 23 | 71 | 1,013 | 3,651 | 10 | 10 [1] | Published |

The value of `myciel3` comes from a recursion over all sets of vertices, which is in the test.

## Source

- **Problem:** the instance of A. Koster in MIPLIB [1].
- **Data:** the graphs are from the [DIMACS collection](https://mat.tepper.cmu.edu/COLOR/instances.html) of M. Trick. The code builds them from their definition [3], so there is no `instances.csv`. The edges are the same as in the files of the collection.

References:

1. MIPLIB 2017, instance [`pw-myciel4`](https://miplib.zib.de/instance_details_pw-myciel4.html).
2. N. G. Kinnersley, "The vertex separation number of a graph equals its path-width", *Information Processing Letters*, vol. 42, no. 6, pp. 345-350, 1992.
3. J. Mycielski, "Sur le coloriage des graphes", *Colloquium Mathematicum*, vol. 3, no. 2, pp. 161-162, 1955.
